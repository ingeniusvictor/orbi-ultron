"""ORBI's public identity while preserving OpenUltron's internal API surface.

The Python package and HTTP endpoints intentionally keep the ``ultron`` name for
upstream compatibility.  User-facing code should import the values in this
module instead of hard-coding a product name.
"""

from __future__ import annotations

import os
import re

ASSISTANT_NAME = os.environ.get("ORBI_ASSISTANT_NAME", "ORBI").strip() or "ORBI"
WAKE_WORD = os.environ.get("ORBI_WAKE_WORD", ASSISTANT_NAME.title()).strip() or "Orbi"


def _wake_pattern() -> str:
    """Return STT-friendly spellings for the configured wake word."""

    if WAKE_WORD.casefold() == "orbi":
        variants = ("orbi", "orby", "orbit", "orb i", "or bee", "órbi")
    else:
        variants = (WAKE_WORD,)
    return "(?:" + "|".join(re.escape(value) for value in variants) + ")"


WAKE_PATTERN = _wake_pattern()


def creator_name() -> str:
    """Read the local creator name without sending it to a model.

    ``ULTRON_CREATOR`` remains a fallback so existing installations migrate
    without losing their local setting.
    """

    return (
        os.environ.get("ORBI_CREATOR", "").strip()
        or os.environ.get("ULTRON_CREATOR", "").strip()
    )
