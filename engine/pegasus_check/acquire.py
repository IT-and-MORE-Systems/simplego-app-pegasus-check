# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Getting the data off the phone: the commands, not the phone.

This module builds the exact command lines for the two acquisition tools MVT
recommends today and checks that the pinned tools are the ones that run:

  iPhone   pymobiledevice3 (an encrypted, iTunes-compatible backup)
  Android  AndroidQF (the collector that replaced MVT's removed check-adb)

It never runs them on its own: running one is a step the App shows, after
consent, with the phone in the hand of the person who uses it. Passwords and keys never appear
in a command line the App writes to a log (see `redact`).
"""
import hashlib
import pathlib
import platform
import shutil

from .mvtrun import pins


class Command:
    def __init__(self, key, argv, needs_user=None, cwd=None, secret_args=()):
        self.key = key              # text key for the step's explanation on the screen
        self.argv = list(argv)
        self.needs_user = needs_user  # text key for what the owner must do on the phone
        self.cwd = cwd
        self._secret = set(secret_args)

    def redact(self):
        return [("***" if i in self._secret else a) for i, a in enumerate(self.argv)]


def ios_plan(pmd3: str, backup_dir, backup_password: str) -> list:
    """Encrypted backup of an iPhone. The password is the one the owner chooses
    for the backup; MVT needs it again to open the backup."""
    d = str(backup_dir)
    return [
        Command("ios_list", [pmd3, "usbmux", "list"]),
        Command("ios_pair", [pmd3, "lockdown", "pair"], needs_user="ios_tap_trust"),
        Command("ios_encrypt_on", [pmd3, "backup2", "encryption", "on", backup_password],
                needs_user="ios_backup_password", secret_args=(4,)),
        Command("ios_backup", [pmd3, "backup2", "backup", "--full", d], needs_user="ios_keep_unlocked"),
    ]


class AndroidOptions:
    """What AndroidQF collects. The defaults take the least that still lets MVT
    work; every optional item is something the owner chooses on the screen."""

    def __init__(self, backup="sms", download="none", intrusion_logs=False,
                 hash_files=False, browser_history=False):
        if backup not in ("sms", "all", "none") or download not in ("all", "non-system", "none"):
            raise ValueError("unknown option")
        self.backup = backup
        self.download = download
        self.intrusion_logs = intrusion_logs
        self.hash_files = hash_files
        self.browser_history = browser_history


def android_plan(aqf: str, out_dir, age_recipient: str, opts: AndroidOptions = None, serial: str = None) -> list:
    """AndroidQF reads key.txt in its working folder and then writes
    <uuid>.zip.age: the archive is encrypted while it is written."""
    opts = opts or AndroidOptions()
    yn = lambda b: "yes" if b else "no"
    argv = [aqf, "-non-interactive", "-output", str(out_dir),
            "-backup", opts.backup, "-download", opts.download, "-remove-trusted", "no",
            "-intrusion-logs", yn(opts.intrusion_logs), "-hash-files", yn(opts.hash_files),
            "-browser-history", yn(opts.browser_history), "-magisk-modules", "no"]
    if serial:
        argv += ["-serial", serial]
    needs = "android_confirm_backup" if opts.backup != "none" else "android_allow_debugging"
    return [Command("android_collect", argv, needs_user=needs, cwd=str(out_dir))], age_recipient


def write_age_key_file(out_dir, recipient: str) -> pathlib.Path:
    p = pathlib.Path(out_dir) / "key.txt"
    p.write_text("# age recipient for this acquisition (public key)\n" + recipient + "\n")
    return p


def _platform_key():
    m = platform.machine().lower()
    arch = "arm64" if m in ("aarch64", "arm64") else "amd64"
    return ("windows_" if platform.system() == "Windows" else "linux_") + arch


def verify_androidqf(path) -> dict:
    """The AndroidQF binary must be exactly the pinned release asset."""
    pin = pins()["androidqf"]
    asset = pin["assets"][_platform_key()]
    sha = hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
    if sha != asset["sha256"]:
        raise ValueError("AndroidQF is not the pinned release (hash differs)")
    return {"version": pin["version"], "asset": asset["name"], "sha256": sha}


def detect_tools(extra_path=None) -> dict:
    """Which acquisition tools can be found. Nothing is run."""
    p = extra_path
    return {
        "pymobiledevice3": shutil.which("pymobiledevice3", path=p),
        "androidqf": shutil.which("androidqf", path=p),
        "usbmuxd": shutil.which("usbmuxd", path=p),
    }
