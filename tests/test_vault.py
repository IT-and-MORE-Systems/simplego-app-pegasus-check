# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
import os
import secrets

import pytest

from pegasus_check.errors import VaultError
from pegasus_check.paths import Layout
from pegasus_check.vault import (OpenReader, SealWriter, Vault, open_bytes, open_dir, open_json, seal_bytes, seal_dir,
                           seal_json, shred_tree)
from tests.conftest import FAST_KDF


def test_blob_round_trip_and_tamper():
    k = secrets.token_bytes(32)
    blob = seal_bytes(k, b"private text", b"aad")
    assert b"private text" not in blob
    assert open_bytes(k, blob, b"aad") == b"private text"
    with pytest.raises(VaultError):
        open_bytes(secrets.token_bytes(32), blob, b"aad")      # wrong key
    with pytest.raises(VaultError):
        open_bytes(k, blob, b"other")                           # moved to another check
    bad = bytearray(blob)
    bad[-1] ^= 1
    with pytest.raises(VaultError):
        open_bytes(k, bytes(bad), b"aad")                       # changed bytes


def test_json_round_trip():
    k = secrets.token_bytes(32)
    assert open_json(k, seal_json(k, {"a": [1, 2]}, b"x"), b"x") == {"a": [1, 2]}


def _make_tree(root, size=3_000_000):
    (root / "sub").mkdir(parents=True)
    (root / "a.txt").write_bytes(b"first file " * 10)
    (root / "sub" / "big.bin").write_bytes(os.urandom(size))
    return root


def test_stream_round_trip_and_wrong_key(tmp_path):
    k = secrets.token_bytes(32)
    src = _make_tree(tmp_path / "src")
    seal_dir(k, src, tmp_path / "x.sealed", b"data:1")
    raw = (tmp_path / "x.sealed").read_bytes()
    assert b"first file" not in raw
    open_dir(k, tmp_path / "x.sealed", tmp_path / "out", b"data:1")
    assert (tmp_path / "out" / "a.txt").read_bytes() == (src / "a.txt").read_bytes()
    assert (tmp_path / "out" / "sub" / "big.bin").read_bytes() == (src / "sub" / "big.bin").read_bytes()
    with pytest.raises(VaultError):
        open_dir(secrets.token_bytes(32), tmp_path / "x.sealed", tmp_path / "o2", b"data:1")
    with pytest.raises(VaultError):
        open_dir(k, tmp_path / "x.sealed", tmp_path / "o3", b"data:OTHER")


def test_stream_cut_off_is_detected(tmp_path):
    k = secrets.token_bytes(32)
    src = _make_tree(tmp_path / "src", size=3_500_000)
    seal_dir(k, src, tmp_path / "x.sealed", b"d")
    raw = (tmp_path / "x.sealed").read_bytes()
    # cut after the first chunk boundary: still looks like a stream, but the final chunk is gone
    cut = 12 + 4 + int.from_bytes(raw[12:16], "big")
    (tmp_path / "cut.sealed").write_bytes(raw[:cut])
    with pytest.raises(VaultError):
        open_dir(k, tmp_path / "cut.sealed", tmp_path / "o", b"d")


def test_stream_chunks_cannot_be_reordered(tmp_path):
    k = secrets.token_bytes(32)
    w = SealWriter(tmp_path / "s", k, b"d")
    w.write(os.urandom(2_500_000))
    w.close()
    raw = (tmp_path / "s").read_bytes()
    pos, chunks = 12, []
    while pos < len(raw):
        n = int.from_bytes(raw[pos:pos + 4], "big")
        chunks.append(raw[pos:pos + 4 + n])
        pos += 4 + n
    assert len(chunks) >= 3
    swapped = raw[:12] + chunks[1] + chunks[0] + b"".join(chunks[2:])
    (tmp_path / "bad").write_bytes(swapped)
    r = OpenReader(tmp_path / "bad", k, b"d")
    with pytest.raises(VaultError):
        r.read(10)


def test_unsafe_archive_paths_are_refused(tmp_path):
    import io, tarfile
    k = secrets.token_bytes(32)
    w = SealWriter(tmp_path / "evil", k, b"d")
    with tarfile.open(fileobj=w, mode="w|") as tf:
        info = tarfile.TarInfo("../escape.txt")
        info.size = 4
        tf.addfile(info, io.BytesIO(b"evil"))
    w.close()
    with pytest.raises(VaultError):
        open_dir(k, tmp_path / "evil", tmp_path / "o", b"d")
    assert not (tmp_path / "escape.txt").exists()


def test_vault_passphrase(tmp_path):
    lay = Layout(tmp_path / "h")
    v = Vault.create(lay, "long enough passphrase", kdf=FAST_KDF)
    key = v.new_check_key("abc123")
    assert Vault.unlock(lay, "long enough passphrase").check_key("abc123") == key
    with pytest.raises(VaultError):
        Vault.unlock(lay, "wrong passphrase!!")
    with pytest.raises(VaultError):
        Vault.create(Layout(tmp_path / "h2"), "short")


def test_check_key_is_bound_to_its_check(tmp_path, vault, layout):
    vault.new_check_key("aaaaaaaaaaaa")
    vault.new_check_key("bbbbbbbbbbbb")
    # moving one check's wrapped key into another check's folder must not open
    (layout.check_dir("bbbbbbbbbbbb") / "key.wrap").write_bytes((layout.check_dir("aaaaaaaaaaaa") / "key.wrap").read_bytes())
    with pytest.raises(VaultError):
        vault.check_key("bbbbbbbbbbbb")


def test_shred_tree_removes_everything_and_not_through_symlinks(tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("must survive")
    t = tmp_path / "t"
    (t / "d").mkdir(parents=True)
    (t / "d" / "f").write_bytes(b"x" * 5000)
    try:
        os.symlink(outside, t / "link")
    except (OSError, NotImplementedError):
        pass
    n = shred_tree(t)
    assert n >= 1
    assert not t.exists()
    assert outside.read_text() == "must survive"
