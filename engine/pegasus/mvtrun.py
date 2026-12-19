# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Runs the pinned MVT as a separate, unmodified program.

MVT is installed into its own Python environment from a hash-locked
requirements file (`pip --require-hashes`); this module never imports MVT.
It starts `mvt-ios` or `mvt-android` as a child process, reads the JSON files
MVT writes, and nothing else.

Nothing goes out: MVT is started with its update checks and its network
access (short-link resolving, VirusTotal) switched off, and, where the kernel
allows it, inside an empty network namespace (`unshare -rn`), so that it
could not connect even if a setting were wrong.
"""
import hashlib
import json
import os
import pathlib
import plistlib
import shutil
import subprocess
import sys
import time

from .errors import RuntimeProblem

DATA = pathlib.Path(__file__).with_name("data")


def pins() -> dict:
    return json.loads((DATA / "pins.json").read_text())


def _lock_pairs(lock_text: str):
    out = {}
    for line in lock_text.splitlines():
        line = line.strip()
        if line and line[0].isalnum() and "==" in line:
            name, ver = line.rstrip(" \\").split("==", 1)
            out[name.lower().replace("_", "-")] = ver.strip()
    return out


def sandbox_available() -> bool:
    exe = shutil.which("unshare")
    if not exe:
        return False
    try:
        return subprocess.run([exe, "-rn", "true"], capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


class RunInfo:
    def __init__(self, returncode, seconds, sandbox, mvt_version):
        self.returncode = returncode
        self.seconds = seconds
        self.sandbox = sandbox
        self.mvt_version = mvt_version


class MvtRuntime:
    def __init__(self, venv, sandbox="auto", pin=None):
        self.venv = pathlib.Path(venv)
        self.pin = pin or pins()["mvt"]
        self.sandbox = "netns" if (sandbox == "auto" and sandbox_available()) else ("netns" if sandbox == "netns" else "env")
        if sandbox == "netns" and not sandbox_available():
            raise RuntimeProblem("a network namespace was requested but is not available")

    # -- installation and verification --------------------------------------
    def _exe(self, name):
        p = self.venv / "bin" / name
        if not p.exists():
            raise RuntimeProblem("MVT is not installed in its own environment yet")
        return str(p)

    @staticmethod
    def install(venv, python=None):
        """Create the environment and install MVT from the hash-locked file.
        pip refuses any file whose hash differs from the lock."""
        venv = pathlib.Path(venv)
        p = pins()["mvt"]
        lock = DATA / p["lock_file"]
        if hashlib.sha256(lock.read_bytes()).hexdigest() != p["lock_sha256"]:
            raise RuntimeProblem("the lock file was changed: it does not match the pinned hash")
        py = python or sys.executable
        subprocess.run([py, "-m", "venv", str(venv)], check=True)
        subprocess.run([str(venv / "bin" / "pip"), "install", "--require-hashes", "--no-deps",
                        "-r", str(lock)], check=True)

    def verify(self) -> dict:
        """Check what is installed against the lock and the pin."""
        p = self.pin
        lock = DATA / p["lock_file"]
        text = lock.read_text()
        if hashlib.sha256(lock.read_bytes()).hexdigest() != p["lock_sha256"]:
            raise RuntimeProblem("the lock file does not match the pinned hash")
        if "--hash=sha256:" + p["wheel_sha256"] not in text:
            raise RuntimeProblem("the pinned MVT wheel hash is not in the lock file")
        want = _lock_pairs(text)
        py = str(self.venv / "bin" / "python")
        if not os.path.exists(py):
            raise RuntimeProblem("MVT is not installed in its own environment yet")
        code = ("import importlib.metadata as m,json;"
                "print(json.dumps({d.metadata['Name'].lower().replace('_','-'):d.version for d in m.distributions()}))")
        r = subprocess.run([py, "-I", "-c", code], capture_output=True, text=True, timeout=60)
        have = json.loads(r.stdout)
        for name, ver in want.items():
            if have.get(name) != ver:
                raise RuntimeProblem("installed package %s differs from the lock" % name)
        extra = sorted(set(have) - set(want) - {"pip", "setuptools", "wheel", "distribute"})
        if extra:
            raise RuntimeProblem("unexpected package in the MVT environment: " + ", ".join(extra))
        if have.get("mvt") != p["version"]:
            raise RuntimeProblem("MVT is not the pinned version")
        return {"mvt_version": p["version"], "packages": len(want), "lock_sha256": p["lock_sha256"]}

    # -- running ---------------------------------------------------------------
    def _env(self, home_dir, password=None):
        env = {"PATH": "/usr/bin:/bin", "HOME": str(home_dir), "LANG": "C.UTF-8", "NO_COLOR": "1",
               "COLUMNS": "200", "TERM": "dumb", "MVT_NETWORK_ACCESS_ALLOWED": "false",
               "PYTHONIOENCODING": "utf-8"}
        if password is not None:
            env["MVT_IOS_BACKUP_PASSWORD"] = password
        return env

    def _cmd(self, tool, *args):
        base = [self._exe(tool), "--disable-update-check", "--disable-indicator-update-check"]
        cmd = base + list(args)
        if self.sandbox == "netns":
            cmd = [shutil.which("unshare"), "-rn"] + cmd
        return cmd

    def _run(self, cmd, work_dir, log_name, password=None, timeout=4 * 3600) -> RunInfo:
        work = pathlib.Path(work_dir)
        home = work / "mvt-home"
        home.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        with open(work / log_name, "wb") as log:
            r = subprocess.run(cmd, env=self._env(home, password), stdout=log, stderr=subprocess.STDOUT,
                               stdin=subprocess.DEVNULL, timeout=timeout)
        return RunInfo(r.returncode, round(time.time() - t0, 1), self.sandbox, self.pin["version"])

    def ios_is_encrypted(self, backup_dir) -> bool:
        mp = pathlib.Path(backup_dir) / "Manifest.plist"
        if not mp.is_file():
            return False
        with open(mp, "rb") as f:
            return bool(plistlib.load(f).get("IsEncrypted"))

    def ios_decrypt(self, backup_dir, dest, work_dir, password) -> RunInfo:
        cmd = self._cmd("mvt-ios", "decrypt-backup", "-d", str(dest), str(backup_dir))
        return self._run(cmd, work_dir, "mvt-decrypt.log", password=password)

    def ios_check_backup(self, backup_dir, out_dir, stix_files, work_dir) -> RunInfo:
        args = ["check-backup"]
        for f in stix_files:
            args += ["-i", str(f)]
        args += ["-o", str(out_dir), str(backup_dir)]
        return self._run(self._cmd("mvt-ios", *args), work_dir, "mvt.log")

    def android_check_androidqf(self, aqf_path, out_dir, stix_files, work_dir) -> RunInfo:
        args = ["check-androidqf", "--non-interactive"]
        for f in stix_files:
            args += ["-i", str(f)]
        args += ["-o", str(out_dir), str(aqf_path)]
        return self._run(self._cmd("mvt-android", *args), work_dir, "mvt.log")
