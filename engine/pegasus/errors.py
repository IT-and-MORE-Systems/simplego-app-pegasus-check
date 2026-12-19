# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Error types. Messages never contain secrets or device identifiers."""


class PegasusError(Exception):
    """Base class."""


class ConsentRequired(PegasusError):
    """No valid consent for this check: nothing is read from the phone."""


class VaultError(PegasusError):
    """Wrong passphrase, damaged vault or damaged sealed file."""


class TorUnavailable(PegasusError):
    """Tor is not reachable. There is no fallback to a direct connection."""


class FetchError(PegasusError):
    """An indicator list could not be fetched or is not what it claims."""


class RuntimeProblem(PegasusError):
    """The pinned MVT is missing, changed or cannot be started safely."""


class ParseError(PegasusError):
    """MVT output is not in the expected shape."""
