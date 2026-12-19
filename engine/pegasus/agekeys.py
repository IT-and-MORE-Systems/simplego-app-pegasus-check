# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""age encryption for the Android acquisition, so the data is encrypted from
the moment it reaches the laptop. AndroidQF encrypts its archive to an age
public key it finds in key.txt; we make a key pair per check, keep the secret
half sealed in the vault, and decrypt only inside the work folder."""
import pyrage


def new_identity():
    """Returns (secret identity string, public recipient string)."""
    ident = pyrage.x25519.Identity.generate()
    return str(ident), str(ident.to_public())


def decrypt_file(identity_str: str, src, dst) -> None:
    ident = pyrage.x25519.Identity.from_str(identity_str)
    pyrage.decrypt_file(str(src), str(dst), [ident])


def encrypt_file(recipient_str: str, src, dst) -> None:
    """Only used by the tests, to stand in for AndroidQF."""
    pyrage.encrypt_file(str(src), str(dst), [pyrage.x25519.Recipient.from_str(recipient_str)])
