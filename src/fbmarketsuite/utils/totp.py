"""Zero-dependency RFC 6238 TOTP generation for Facebook 2FA checkpoints.

Implements the standard HOTP/TOTP algorithm (RFC 4226 / RFC 6238) with
HMAC-SHA1, a 30-second step, and 6-digit codes using only the standard
library, so saved Marketplace accounts can resolve two-factor prompts
without third-party packages such as pyotp.
"""

from __future__ import annotations

import base64
import hmac
import hashlib
import secrets
import struct
import time
from typing import Optional


DEFAULT_STEP_SECONDS = 30
DEFAULT_DIGITS = 6
# Facebook TOTP secrets are issued in the same base32 alphabet (RFC 4648).
_BASE32_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"


def normalize_secret(raw_secret: str) -> str:
    """Uppercase, strip spaces/dashes, and pad an RFC 4648 base32 secret."""
    cleaned = "".join(
        char
        for char in str(raw_secret or "").strip().upper()
        if char.isalnum()
    )
    padding = (-len(cleaned)) % 8
    return cleaned + ("=" * padding)


def is_valid_secret(raw_secret: Optional[str]) -> bool:
    """True when the value decodes as a usable base32 TOTP secret."""
    if not raw_secret or not str(raw_secret).strip():
        return False
    normalized = normalize_secret(raw_secret)
    if not normalized.strip("="):
        return False
    try:
        decoded = base64.b32decode(normalized, casefold=True)
    except Exception:
        return False
    # A real shared secret holds at least one full HMAC-SHA1 block of entropy
    # in practice; anything under 8 bytes is almost certainly user error.
    return len(decoded) >= 8


def hotp(secret: str, counter: int, digits: int = DEFAULT_DIGITS) -> str:
    """Compute the RFC 4226 HOTP value for one counter step."""
    key = base64.b32decode(normalize_secret(secret), casefold=True)
    message = struct.pack(">Q", int(counter))
    digest = hmac.new(key, message, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    truncated = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(truncated % (10 ** digits)).zfill(digits)


def totp(
    secret: str,
    at_time: Optional[float] = None,
    step_seconds: int = DEFAULT_STEP_SECONDS,
    digits: int = DEFAULT_DIGITS,
) -> str:
    """Generate the current RFC 6238 6-digit code for a base32 secret."""
    moment = time.time() if at_time is None else float(at_time)
    counter = int(moment // max(1, int(step_seconds)))
    return hotp(secret, counter, digits=digits)


def current_window_bounds(step_seconds: int = DEFAULT_STEP_SECONDS) -> tuple[int, int]:
    """Return (counter, seconds_remaining) for the live TOTP window."""
    moment = time.time()
    step = max(1, int(step_seconds))
    counter = int(moment // step)
    return counter, step - int(moment % step)


def generate_fresh_code(secret: str) -> tuple[str, int]:
    """Return (code, seconds_remaining); regenerates when the window is nearly over.

    Submitting a code in the final seconds of its validity window frequently
    fails server-side validation, so a fresh code is minted when less than a
    quarter of the window remains.
    """
    counter, remaining = current_window_bounds()
    if remaining <= max(2, DEFAULT_STEP_SECONDS // 4):
        counter += 1
        remaining += DEFAULT_STEP_SECONDS
    return hotp(secret, counter), remaining


def random_test_secret(bytes_entropy: int = 20) -> str:
    """Emit a valid base32 secret; used by unit tests and diagnostics only."""
    raw = secrets.token_bytes(max(10, int(bytes_entropy)))
    return base64.b32encode(raw).decode("ascii").rstrip("=")
