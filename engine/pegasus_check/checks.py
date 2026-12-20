# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""A check from start to delete.

Order of a check: new -> consent -> (acquire into the work folder) ->
analyze -> sealed result -> work folder wiped. Every step that touches phone
data calls `_require_consent` first; there is no other way in.
"""
import json
import os
import pathlib
import secrets
import time
import zipfile

from . import agekeys, consent as consent_mod, indicators
from .errors import ConsentRequired, FetchError, PegasusError, RuntimeProblem, VaultError
from .results import Result, parse_output
from .vault import Vault, open_bytes, open_dir, open_json, seal_bytes, seal_dir, seal_json, shred_tree

PLATFORMS = ("ios", "android")


def _stamp(now=None):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now if now is not None else time.time()))


class DeleteReport:
    def __init__(self, check_id, files, key_destroyed, remaining):
        self.check_id = check_id
        self.files = files
        self.key_destroyed = key_destroyed
        self.remaining = remaining

    @property
    def complete(self):
        return self.key_destroyed and not self.remaining


class CheckStore:
    def __init__(self, layout, vault: Vault, runtime=None, clock=time.time):
        self.layout = layout
        self.vault = vault
        self.runtime = runtime
        self.clock = clock

    # -- meta ------------------------------------------------------------------
    def _meta_path(self, cid):
        return self.layout.check_dir(cid) / "meta.sealed"

    def _read_meta(self, cid):
        key = self.vault.check_key(cid)
        try:
            blob = self._meta_path(cid).read_bytes()
        except OSError:
            raise VaultError("this check does not exist")
        return open_json(key, blob, b"meta:" + cid.encode()), key

    def _write_meta(self, cid, key, meta):
        p = self._meta_path(cid)
        tmp = p.with_suffix(".tmp")
        tmp.write_bytes(seal_json(key, meta, b"meta:" + cid.encode()))
        os.replace(tmp, p)

    # -- lifecycle ---------------------------------------------------------------
    def new_check(self, platform, lang="en") -> str:
        if platform not in PLATFORMS:
            raise ValueError("platform must be ios or android")
        cid = secrets.token_hex(6)
        key = self.vault.new_check_key(cid)
        self._write_meta(cid, key, {"id": cid, "platform": platform, "lang": lang, "state": "created",
                                    "created_at": _stamp(self.clock()), "consent": None})
        return cid

    def give_consent(self, cid, accepted_items, confirmed_by, present) -> None:
        meta, key = self._read_meta(cid)
        rec = consent_mod.confirm(cid, meta["platform"], accepted_items, confirmed_by, present,
                                  lang=meta["lang"], now=self.clock())
        meta["consent"] = rec.to_dict()
        meta["state"] = "consented"
        self._write_meta(cid, key, meta)

    def _require_consent(self, cid):
        meta, key = self._read_meta(cid)
        c = meta.get("consent")
        if not c:
            raise ConsentRequired("there is no consent for this check")
        rec = consent_mod.ConsentRecord.from_dict(c)
        if not rec.is_valid_for(cid, meta["platform"]):
            raise ConsentRequired("the consent does not belong to this check")
        return meta, key

    def prepare_workdir(self, cid) -> pathlib.Path:
        """The only place phone data may be written. Needs consent."""
        self._require_consent(cid)
        w = self.layout.work_dir(cid)
        w.mkdir(parents=True, exist_ok=True)
        os.chmod(w, 0o700)
        (w / "acquired").mkdir(exist_ok=True)
        return w

    def android_age_recipient(self, cid) -> str:
        """Key pair for AndroidQF's encrypted archive. The secret half is sealed."""
        meta, key = self._require_consent(cid)
        secret, recipient = agekeys.new_identity()
        (self.layout.check_dir(cid) / "age.sealed").write_bytes(
            seal_bytes(key, secret.encode(), b"age:" + cid.encode()))
        return recipient

    # -- analysis ----------------------------------------------------------------
    def analyze(self, cid, input_path, backup_password=None, keep_data=False, manifest=None,
                lists_stale=None) -> Result:
        meta, key = self._require_consent(cid)
        if self.runtime is None:
            raise RuntimeProblem("no MVT runtime is configured")
        manifest = manifest if manifest is not None else indicators.load_manifest(self.layout)
        stix = indicators.active_files(self.layout, manifest)
        if not stix:
            raise FetchError("there are no indicator lists yet: update them over Tor first")
        summ = indicators.summary(manifest, now=None)
        stale = summ.get("stale", False) if lists_stale is None else lists_stale
        work = self.prepare_workdir(cid)
        out = work / "out"
        try:
            src = pathlib.Path(input_path)
            if meta["platform"] == "ios":
                if self.runtime.ios_is_encrypted(src):
                    if not backup_password:
                        raise PegasusError("this backup is encrypted: the backup password is needed")
                    dec = work / "decrypted"
                    info = self.runtime.ios_decrypt(src, dec, work, backup_password)
                    if info.returncode != 0:
                        raise PegasusError("the backup could not be decrypted (wrong password?)")
                    src = dec
                info = self.runtime.ios_check_backup(src, out, stix, work)
            else:
                src = self._open_android(cid, key, src, work)
                info = self.runtime.android_check_androidqf(src, out, stix, work)
            if info.returncode != 0 or not (out / "info.json").exists():
                raise PegasusError("MVT did not finish (exit code %d)" % info.returncode)
            res = parse_output(out, meta["platform"], cid, _stamp(self.clock()), info.mvt_version,
                               info.sandbox, manifest=manifest, lists_stale=stale)
            (self.layout.check_dir(cid) / "result.sealed").write_bytes(
                seal_json(key, res.to_dict(), b"result:" + cid.encode()))
            if keep_data:
                seal_dir(key, out, self.layout.check_dir(cid) / "data.sealed", b"data:" + cid.encode())
            meta.update({"state": "done", "verdict": res.verdict, "mvt_version": res.mvt_version,
                         "indicator_fetched": res.indicator_fetch_date,
                         "indicator_newest": res.newest_indicator_date, "kept_data": bool(keep_data)})
            self._write_meta(cid, key, meta)
            return res
        except Exception:
            meta["state"] = "failed"
            try:
                self._write_meta(cid, key, meta)
            except Exception:
                pass
            raise
        finally:
            shred_tree(work)

    def _open_android(self, cid, key, src: pathlib.Path, work: pathlib.Path):
        if src.is_dir():
            return src
        if src.name.endswith(".age"):
            blob = (self.layout.check_dir(cid) / "age.sealed").read_bytes()
            secret = open_bytes(key, blob, b"age:" + cid.encode()).decode()
            plain = work / "acquisition.zip"
            agekeys.decrypt_file(secret, src, plain)
            src = plain
        if zipfile.is_zipfile(src):
            dest = work / "androidqf"
            with zipfile.ZipFile(src) as z:
                root = dest.resolve()
                for n in z.namelist():
                    t = (dest / n).resolve()
                    if root != t and root not in t.parents:
                        raise PegasusError("the acquisition holds an unsafe path")
                z.extractall(dest)
            return dest
        raise PegasusError("the acquisition is not a folder or a zip archive")

    # -- reading -----------------------------------------------------------------
    def open_result(self, cid) -> Result:
        meta, key = self._read_meta(cid)
        blob = (self.layout.check_dir(cid) / "result.sealed").read_bytes()
        return Result.from_dict(open_json(key, blob, b"result:" + cid.encode()))

    def open_kept_data(self, cid, dest):
        meta, key = self._read_meta(cid)
        open_dir(key, self.layout.check_dir(cid) / "data.sealed", dest, b"data:" + cid.encode())

    def list_history(self):
        items = []
        if not self.layout.checks.is_dir():
            return items
        for d in sorted(self.layout.checks.iterdir()):
            if not d.is_dir():
                continue
            try:
                meta, _ = self._read_meta(d.name)
            except (VaultError, PegasusError):
                continue
            items.append({"id": meta["id"], "created_at": meta["created_at"], "platform": meta["platform"],
                          "state": meta["state"], "verdict": meta.get("verdict"),
                          "indicator_newest": meta.get("indicator_newest", ""),
                          "indicator_fetched": meta.get("indicator_fetched", ""),
                          "mvt_version": meta.get("mvt_version", "")})
        items.sort(key=lambda m: m["created_at"], reverse=True)
        return items

    # -- delete ------------------------------------------------------------------
    def delete_check(self, cid) -> DeleteReport:
        """Crypto-shred first (the wrapped key), then overwrite and remove every
        file of the check and its work folder."""
        d = self.layout.check_dir(cid)
        w = self.layout.work_dir(cid)
        files = 0
        key_destroyed = not (d / "key.wrap").exists()
        if (d / "key.wrap").exists():
            files += shred_tree(d / "key.wrap")
            key_destroyed = True
        files += shred_tree(d)
        files += shred_tree(w)
        remaining = [str(p) for p in (d, w) if p.exists()]
        return DeleteReport(cid, files, key_destroyed, remaining)

    def delete_all(self):
        reports = []
        for it in self.list_history():
            reports.append(self.delete_check(it["id"]))
        # also anything unreadable or half-made
        for base in (self.layout.checks, self.layout.work):
            if base.is_dir():
                for d in list(base.iterdir()):
                    reports.append(self.delete_check(d.name))
        return reports
