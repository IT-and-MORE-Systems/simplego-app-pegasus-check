# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Encryption at rest and clean deletion.

Primitives (no own cryptography): scrypt (RFC 7914, Python stdlib) turns the
passphrase into the vault master key; AES-256-GCM (the `cryptography`
package, OpenSSL) seals everything. Every check has its own random data key,
stored only wrapped by the master key. Deleting a check deletes its wrapped
key and its files; without the key what is left on a disk is noise.

Streams (archives of phone data) are sealed in 1 MiB chunks. Each chunk's
nonce holds a random prefix and a counter, and the associated data holds the
check id and a final-chunk flag, so reordering, cutting off or moving a file
to another check is detected.
"""
import hashlib
import io
import json
import os
import pathlib
import struct
import tarfile
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .errors import VaultError

MAGIC_BLOB = b"PGS1"
MAGIC_STREAM = b"PGF1"
CHUNK = 1024 * 1024
KDF_DEFAULT = {"name": "scrypt", "n": 2 ** 15, "r": 8, "p": 1}
_CANARY = b"simplego-pegasus-check-vault-ok"


def _scrypt(passphrase: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(passphrase.encode("utf-8"), salt=salt, n=n, r=r, p=p,
                          maxmem=256 * 1024 * 1024, dklen=32)


def seal_bytes(key: bytes, plaintext: bytes, aad: bytes = b"") -> bytes:
    nonce = secrets.token_bytes(12)
    return MAGIC_BLOB + nonce + AESGCM(key).encrypt(nonce, plaintext, aad)


def open_bytes(key: bytes, blob: bytes, aad: bytes = b"") -> bytes:
    if blob[:4] != MAGIC_BLOB or len(blob) < 4 + 12 + 16:
        raise VaultError("sealed data is damaged")
    try:
        return AESGCM(key).decrypt(blob[4:16], blob[16:], aad)
    except InvalidTag:
        raise VaultError("sealed data does not open: wrong key or damaged")


def seal_json(key: bytes, obj, aad: bytes = b"") -> bytes:
    return seal_bytes(key, json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8"), aad)


def open_json(key: bytes, blob: bytes, aad: bytes = b""):
    return json.loads(open_bytes(key, blob, aad).decode("utf-8"))


class SealWriter(io.RawIOBase):
    """File-like object that writes AES-GCM sealed chunks to a file."""

    def __init__(self, path, key: bytes, aad: bytes):
        self._f = open(path, "wb")
        self._aead = AESGCM(key)
        self._aad = aad
        self._prefix = secrets.token_bytes(8)
        self._i = 0
        self._buf = bytearray()
        self._f.write(MAGIC_STREAM + self._prefix)

    def writable(self):
        return True

    def _nonce(self, i):
        return self._prefix + struct.pack(">I", i)

    def _emit(self, data: bytes, final: bool):
        ct = self._aead.encrypt(self._nonce(self._i), data, self._aad + (b"F" if final else b"M"))
        self._f.write(struct.pack(">I", len(ct)) + ct)
        self._i += 1

    def write(self, b):
        self._buf += b
        while len(self._buf) > CHUNK:
            self._emit(bytes(self._buf[:CHUNK]), False)
            del self._buf[:CHUNK]
        return len(b)

    def close(self):
        if not self.closed:
            self._emit(bytes(self._buf), True)
            self._f.flush()
            os.fsync(self._f.fileno())
            self._f.close()
        super().close()


class OpenReader(io.RawIOBase):
    """File-like object that reads and checks a sealed stream."""

    def __init__(self, path, key: bytes, aad: bytes):
        self._f = open(path, "rb")
        head = self._f.read(12)
        if head[:4] != MAGIC_STREAM or len(head) != 12:
            raise VaultError("sealed archive is damaged")
        self._prefix = head[4:]
        self._aead = AESGCM(key)
        self._aad = aad
        self._i = 0
        self._buf = b""
        self._done = False

    def readable(self):
        return True

    def _next(self):
        hdr = self._f.read(4)
        if len(hdr) != 4:
            raise VaultError("sealed archive is cut off")
        (n,) = struct.unpack(">I", hdr)
        ct = self._f.read(n)
        if len(ct) != n:
            raise VaultError("sealed archive is cut off")
        nonce = self._prefix + struct.pack(">I", self._i)
        # The final flag is not stored: try "more", then "final".
        for flag, final in ((b"M", False), (b"F", True)):
            try:
                pt = self._aead.decrypt(nonce, ct, self._aad + flag)
                break
            except InvalidTag:
                continue
        else:
            raise VaultError("sealed archive does not open: wrong key or damaged")
        self._i += 1
        self._done = final
        return pt

    def readinto(self, b):
        while not self._buf and not self._done:
            self._buf = self._next()
        n = min(len(b), len(self._buf))
        b[:n] = self._buf[:n]
        self._buf = self._buf[n:]
        return n

    def close(self):
        if not self.closed:
            if not self._done and not self._buf:
                pass
            self._f.close()
        super().close()


def seal_dir(key: bytes, src_dir, dst_file, aad: bytes) -> None:
    """Pack a folder into a tar stream and seal it."""
    w = SealWriter(dst_file, key, aad)
    try:
        with tarfile.open(fileobj=w, mode="w|") as tf:
            tf.add(str(src_dir), arcname=".", recursive=True)
    finally:
        w.close()


def open_dir(key: bytes, src_file, dst_dir, aad: bytes) -> None:
    """Unpack a sealed archive into an (empty) folder. Refuses unsafe paths."""
    r = OpenReader(src_file, key, aad)
    dst = pathlib.Path(dst_dir).resolve()
    dst.mkdir(parents=True, exist_ok=True)
    try:
        with tarfile.open(fileobj=io.BufferedReader(r), mode="r|") as tf:
            for m in tf:
                target = (dst / m.name).resolve()
                if dst != target and dst not in target.parents:
                    raise VaultError("sealed archive holds an unsafe path")
                if m.issym() or m.islnk() or m.isdev():
                    raise VaultError("sealed archive holds an unsafe entry")
                tf.extract(m, str(dst), filter="data")
        # make sure the whole stream was read to its final chunk
        while not r._done:
            if r.read(CHUNK) == b"":
                break
        if not r._done:
            raise VaultError("sealed archive is cut off")
    finally:
        r.close()


def shred_tree(path) -> int:
    """Overwrite every file once with random bytes, then remove the tree.
    Returns the number of files removed. Best effort: see docs/SECURITY_MODEL.md
    (SSD wear levelling, journals and snapshots can keep old blocks; that is why
    everything of value is sealed first and the key is deleted as well)."""
    path = pathlib.Path(path)
    if not path.exists() and not path.is_symlink():
        return 0
    removed = 0
    if path.is_symlink() or path.is_file():
        _shred_file(path)
        return 1
    for root, dirs, files in os.walk(path, topdown=False, followlinks=False):
        for name in files:
            p = pathlib.Path(root) / name
            _shred_file(p)
            removed += 1
        for name in dirs:
            d = pathlib.Path(root) / name
            if d.is_symlink():
                d.unlink()
            else:
                d.rmdir()
    path.rmdir()
    return removed


def _shred_file(p: pathlib.Path):
    try:
        if p.is_symlink():
            p.unlink()
            return
        size = p.stat().st_size
        with open(p, "r+b", buffering=0) as f:
            left = size
            while left > 0:
                n = min(left, CHUNK)
                f.write(secrets.token_bytes(n))
                left -= n
            os.fsync(f.fileno())
    except OSError:
        pass
    try:
        p.unlink()
    except FileNotFoundError:
        pass


class Vault:
    """The unlocked vault: holds the master key in memory only."""

    def __init__(self, layout, master: bytes):
        self.layout = layout
        self._master = master

    # -- creation and opening ------------------------------------------------
    @staticmethod
    def exists(layout) -> bool:
        return layout.vault_file.is_file()

    @classmethod
    def create(cls, layout, passphrase: str, kdf: dict | None = None) -> "Vault":
        if len(passphrase) < 8:
            raise VaultError("the passphrase needs at least 8 characters")
        layout.ensure()
        if layout.vault_file.exists():
            raise VaultError("a vault already exists")
        kdf = dict(kdf or KDF_DEFAULT)
        salt = secrets.token_bytes(16)
        master = _scrypt(passphrase, salt, kdf["n"], kdf["r"], kdf["p"])
        doc = {"v": 1, "kdf": dict(kdf, salt=salt.hex()),
               "verifier": seal_bytes(master, _CANARY, b"vault").hex()}
        tmp = layout.vault_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(doc))
        os.replace(tmp, layout.vault_file)
        return cls(layout, master)

    @classmethod
    def unlock(cls, layout, passphrase: str) -> "Vault":
        try:
            doc = json.loads(layout.vault_file.read_text())
            k = doc["kdf"]
            master = _scrypt(passphrase, bytes.fromhex(k["salt"]), k["n"], k["r"], k["p"])
            if open_bytes(master, bytes.fromhex(doc["verifier"]), b"vault") != _CANARY:
                raise VaultError("wrong passphrase")
        except (OSError, KeyError, ValueError):
            raise VaultError("the vault is missing or damaged")
        except VaultError:
            raise VaultError("wrong passphrase")
        return cls(layout, master)

    # -- per-check keys ------------------------------------------------------
    def new_check_key(self, check_id: str) -> bytes:
        dek = secrets.token_bytes(32)
        d = self.layout.check_dir(check_id)
        d.mkdir(parents=True, exist_ok=True)
        (d / "key.wrap").write_bytes(seal_bytes(self._master, dek, b"key:" + check_id.encode()))
        return dek

    def check_key(self, check_id: str) -> bytes:
        try:
            blob = (self.layout.check_dir(check_id) / "key.wrap").read_bytes()
        except OSError:
            raise VaultError("this check has no key (it was deleted)")
        return open_bytes(self._master, blob, b"key:" + check_id.encode())

    def lock(self):
        self._master = b"\0" * 32
