# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Consent first. Nothing is read from a phone without it.

MVT License 1.1, section 3.0, permits use "provided that the Data Owner must
explicitly consent to the procedure, free from any form of coercion, and must
be fully informed about the nature of the procedure, its privacy implications,
and any data retention and disposal policy." The items below mirror that
sentence one to one. The owner of the phone confirms them personally; the
engine has no switch, flag or remote mode that skips this.
"""
import time

from .errors import ConsentRequired

CONSENT_VERSION = "1"

# Every item must be accepted. Order is the order on the screen.
ITEMS = (
    "what_is_read",       # procedure: what is read from the phone
    "privacy",            # privacy implications
    "where_kept",         # data retention: where results and data stay
    "how_deleted",        # disposal: how everything is deleted
    "limits",             # honest limits: a result is no proof
    "own_free_choice",    # the owner of the phone decides, freely
)


class ConsentRecord:
    """Stored (sealed) with the check. Holds no name and no device data."""

    def __init__(self, check_id, platform, items, version, accepted_at, lang):
        self.check_id = check_id
        self.platform = platform
        self.items = tuple(items)
        self.version = version
        self.accepted_at = accepted_at
        self.lang = lang

    def to_dict(self):
        return {"check_id": self.check_id, "platform": self.platform, "items": list(self.items),
                "version": self.version, "accepted_at": self.accepted_at, "lang": self.lang}

    @classmethod
    def from_dict(cls, d):
        return cls(d["check_id"], d["platform"], d["items"], d["version"], d["accepted_at"], d.get("lang", "en"))

    def is_valid_for(self, check_id, platform) -> bool:
        return (self.version == CONSENT_VERSION and self.check_id == check_id
                and self.platform == platform and set(self.items) == set(ITEMS))


def confirm(check_id, platform, accepted_items, owner_present, lang="en", now=None) -> ConsentRecord:
    """Create the record. `owner_present` is the answer to "is the owner of
    the phone sitting here and confirming this personally?"."""
    if not owner_present:
        raise ConsentRequired("the owner of the phone must confirm this personally")
    missing = [i for i in ITEMS if i not in set(accepted_items)]
    if missing:
        raise ConsentRequired("not accepted: " + ", ".join(missing))
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now if now is not None else time.time()))
    return ConsentRecord(check_id, platform, ITEMS, CONSENT_VERSION, stamp, lang)
