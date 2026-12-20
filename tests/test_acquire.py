# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
import hashlib

import pytest

from pegasus_check import acquire, agekeys
from pegasus_check.mvtrun import pins


def test_ios_plan_is_an_encrypted_full_backup_and_hides_the_password():
    plan = acquire.ios_plan("pymobiledevice3", "/tmp/b", "hunter2-example")
    cmds = [c.argv for c in plan]
    assert ["pymobiledevice3", "backup2", "backup", "--full", "/tmp/b"] in cmds
    assert ["pymobiledevice3", "backup2", "encryption", "on", "hunter2-example"] in cmds
    assert all("hunter2-example" not in " ".join(c.redact()) for c in plan)
    assert any(c.needs_user == "ios_tap_trust" for c in plan)


def test_android_plan_takes_the_least_by_default():
    (cmd,), recipient = acquire.android_plan("androidqf", "/tmp/o", "age1example")
    a = cmd.argv
    assert "-non-interactive" in a and a[a.index("-download") + 1] == "none" and a[a.index("-backup") + 1] == "sms"
    assert a[a.index("-browser-history") + 1] == "no" and a[a.index("-intrusion-logs") + 1] == "no"
    assert "-magisk-modules" in a
    with pytest.raises(ValueError):
        acquire.AndroidOptions(backup="everything")


def test_android_key_file_holds_only_the_public_half(tmp_path):
    secret, recipient = agekeys.new_identity()
    p = acquire.write_age_key_file(tmp_path, recipient)
    text = p.read_text()
    assert recipient in text and secret not in text and recipient.startswith("age1")


def test_age_round_trip(tmp_path):
    secret, recipient = agekeys.new_identity()
    (tmp_path / "p").write_bytes(b"collected data")
    agekeys.encrypt_file(recipient, tmp_path / "p", tmp_path / "p.age")
    assert b"collected data" not in (tmp_path / "p.age").read_bytes()
    agekeys.decrypt_file(secret, tmp_path / "p.age", tmp_path / "p2")
    assert (tmp_path / "p2").read_bytes() == b"collected data"
    other, _ = agekeys.new_identity()
    with pytest.raises(Exception):
        agekeys.decrypt_file(other, tmp_path / "p.age", tmp_path / "p3")


def test_androidqf_must_be_the_pinned_release(tmp_path):
    f = tmp_path / "androidqf"
    f.write_bytes(b"not the real binary")
    with pytest.raises(ValueError):
        acquire.verify_androidqf(f)


def test_pins_are_complete():
    p = pins()
    assert p["mvt"]["version"] == "2026.12.17" and len(p["mvt"]["wheel_sha256"]) == 64
    assert all(len(a["sha256"]) == 64 for a in p["androidqf"]["assets"].values())
    from pegasus_check.mvtrun import DATA
    for k in ("mvt", "pymobiledevice3"):
        lock = DATA / p[k]["lock_file"]
        assert hashlib.sha256(lock.read_bytes()).hexdigest() == p[k]["lock_sha256"]
        assert "--hash=sha256:" in lock.read_text()
