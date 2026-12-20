# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Where things live. Everything is below one folder, so that "delete
everything" has a clear meaning."""
import os
import pathlib


def home() -> pathlib.Path:
    env = os.environ.get("PEGASUS_CHECK_HOME")
    if env:
        return pathlib.Path(env)
    base = os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return pathlib.Path(base) / "simplego-pegasus-check"


class Layout:
    def __init__(self, root: pathlib.Path):
        self.root = pathlib.Path(root)
        self.vault_file = self.root / "vault.json"
        self.indicators = self.root / "indicators"
        self.indicator_files = self.indicators / "files"
        self.manifest = self.indicators / "manifest.json"
        self.checks = self.root / "checks"
        self.work = self.root / "work"

    def ensure(self):
        for p in (self.root, self.indicator_files, self.checks, self.work):
            p.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self.root, 0o700)
        except OSError:
            pass

    def check_dir(self, check_id: str) -> pathlib.Path:
        return self.checks / check_id

    def work_dir(self, check_id: str) -> pathlib.Path:
        return self.work / check_id
