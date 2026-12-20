# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Consent first. Nothing is read from a phone without it.

MVT License 1.1, section 3.0, permits use "provided that the Data Owner must
explicitly consent to the procedure, free from any form of coercion, and must
be fully informed about the nature of the procedure, its privacy implications,
and any data retention and disposal policy." The items below mirror that
sentence one to one.

Who must agree: the licence defines the "Data Owner" (1.17) as the person "who
made legitimate use of the electronic device" from which the data is extracted,
and says that this person "might or might not differ" from the "Device Owner"
(1.16, whoever legally owns the device). So for a company phone the employee
who uses it must consent personally, not only the company; for a family phone
the person who uses it, not only whoever paid for it. The person who uses the
phone confirms the items personally; the engine refuses a confirmation from
someone who only owns or manages the phone, and has no switch, flag or remote
mode that skips this.
"""
import time

from .errors import ConsentRequired

CONSENT_VERSION = "2"      # 2: the person who uses the phone (the Data Owner) must agree; records of version 1 are not valid

# Every item must be accepted. Order is the order on the screen.
ITEMS = (
    "data_owner",         # who agrees: the person who uses the phone, not only its owner
    "what_is_read",       # procedure: what is read from the phone
    "privacy",            # privacy implications
    "where_kept",         # data retention: where results and data stay
    "how_deleted",        # disposal: how everything is deleted
    "limits",             # honest limits: a result is no proof
    "own_free_choice",    # the person who uses the phone decides, freely
)


ROLE_USER = "user"                       # the person who uses the phone: the Data Owner of the licence
ROLE_DEVICE_OWNER_ONLY = "device_owner_only"   # owns or manages the phone, someone else uses it
ROLES = (ROLE_USER, ROLE_DEVICE_OWNER_ONLY)


class ConsentRecord:
    """Stored (sealed) with the check. Holds no name and no device data."""

    def __init__(self, check_id, platform, items, version, accepted_at, lang, confirmed_by=ROLE_USER):
        self.check_id = check_id
        self.platform = platform
        self.items = tuple(items)
        self.version = version
        self.accepted_at = accepted_at
        self.lang = lang
        self.confirmed_by = confirmed_by

    def to_dict(self):
        return {"check_id": self.check_id, "platform": self.platform, "items": list(self.items),
                "version": self.version, "accepted_at": self.accepted_at, "lang": self.lang, "confirmed_by": self.confirmed_by}

    @classmethod
    def from_dict(cls, d):
        return cls(d["check_id"], d["platform"], d["items"], d["version"], d["accepted_at"], d.get("lang", "en"),
                   d.get("confirmed_by", "unknown"))

    def is_valid_for(self, check_id, platform) -> bool:
        return (self.version == CONSENT_VERSION and self.check_id == check_id
                and self.platform == platform and set(self.items) == set(ITEMS) and self.confirmed_by == ROLE_USER)


def confirm(check_id, platform, accepted_items, confirmed_by, present, lang="en", now=None) -> ConsentRecord:
    """Create the record.

    `confirmed_by` says who confirms: ROLE_USER (the person who uses the phone) or ROLE_DEVICE_OWNER_ONLY (someone
    who owns or manages it while another person uses it). Only the first is accepted. `present` is the answer to
    "is that person here and confirming this personally?"."""
    if confirmed_by not in ROLES:
        raise ValueError("unknown role")
    if confirmed_by != ROLE_USER:
        raise ConsentRequired("the person who uses the phone must confirm this personally, not only its owner or employer")
    if not present:
        raise ConsentRequired("the person who uses the phone must confirm this personally")
    missing = [i for i in ITEMS if i not in set(accepted_items)]
    if missing:
        raise ConsentRequired("not accepted: " + ", ".join(missing))
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now if now is not None else time.time()))
    return ConsentRecord(check_id, platform, ITEMS, CONSENT_VERSION, stamp, lang, confirmed_by)
