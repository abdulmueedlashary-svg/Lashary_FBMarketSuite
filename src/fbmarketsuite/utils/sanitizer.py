"""
Error Message Sanitization & User Presentation Utilities
"""

import re


FIREBASE_FRIENDLY_ERRORS = {
    "METHOD DOESN'T ALLOW UNREGISTERED CALLERS": (
        "Sign-in is unavailable because this app's Firebase API key is not accepted. "
        "The app owner must check the key's Google Cloud restrictions."
    ),
    "API_KEY_INVALID": (
        "Sign-in is unavailable because the configured Firebase API key is invalid. "
        "The app owner must update the Firebase configuration."
    ),
    "API_KEY_SERVICE_BLOCKED": (
        "Sign-in is unavailable because Firebase Authentication is not allowed by this API key. "
        "The app owner must update the key's API restrictions."
    ),
    "API_KEY_HTTP_REFERRER_BLOCKED": (
        "Sign-in is unavailable because this desktop app is blocked by the Firebase API key's "
        "website restrictions. The app owner must use a desktop-compatible Firebase key."
    ),
    "EMAIL_EXISTS": "An account already exists for this email. Try signing in instead.",
    "INVALID_LOGIN_CREDENTIALS": "The email or password is incorrect.",
    "INVALID_PASSWORD": "The email or password is incorrect.",
    "EMAIL_NOT_FOUND": "No account was found for this email.",
    "USER_DISABLED": "This account has been disabled. Please contact support.",
    "WEAK_PASSWORD": "Use a stronger password with at least 6 characters.",
    "TOO_MANY_ATTEMPTS_TRY_LATER": "Too many attempts. Please wait a moment and try again.",
    "NETWORK_TIMEOUT": "Firebase took too long to respond. Check your connection and try again.",
    "NETWORK_UNAVAILABLE": "Firebase could not be reached. Check your internet connection and try again.",
    "NETWORK_REQUEST_FAILED": "The network request failed. Check your connection and try again.",
    "INVALID_ID_TOKEN": "Your session expired. Please sign in again.",
    "TOKEN_EXPIRED": "Your session expired. Please sign in again.",
    "ACCOUNT_LOOKUP_MISSING_USER": "Firebase could not find this account. Please sign in again.",
}


_SENSITIVE_ASSIGNMENT = re.compile(
    r"(?i)\b("
    r"password|passwd|pwd|token|access[_-]?token|refresh[_-]?token|id[_-]?token|"
    r"authorization|cookie|cookies|session|secret|secret[_-]?key|"
    r"api[_-]?key|apikey|x-goog-api-key|bot[_-]?token|key|"
    r"c_user|xs|fr|datr|sb"
    r")\b(\s*[:=]\s*)(?:bearer\s+)?([^;\s&]+)"
)
_URL_CREDENTIALS = re.compile(r"(?i)(https?://)([^\s/:@]+):([^\s/@]+)@")
_AUTHORITY_CREDENTIALS = re.compile(r"(?<![/\w])([^\s/:@]+):([^\s/@]+)@(?=[^\s]+)")
_COLON_PROXY_PATTERN = re.compile(r"\b([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+):(\d{2,5}):([^:\s@]+):([^:\s@]+)\b")
_API_KEY_PATTERN = re.compile(r"\b(?:AIza[0-9A-Za-z_-]{20,}|sk-[0-9A-Za-z_-]{16,})\b")
_TELEGRAM_BOT_PATTERN = re.compile(r"(https?://api\.telegram\.org/bot)[^/\s]+")


_EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_WINDOWS_PATH_PATTERN = re.compile(r"[A-Za-z]:\\[^\n\r\"<>|?*]+")


def mask_proxy_display(proxy: str) -> str:
    """Mask proxy credentials for display while leaving host/port intact."""
    text = str(proxy or "").strip()
    if not text:
        return ""
    masked = _URL_CREDENTIALS.sub(r"\1\2:[redacted]@", text)
    masked = _AUTHORITY_CREDENTIALS.sub(r"\1:[redacted]@", masked)
    masked = _COLON_PROXY_PATTERN.sub(r"\1:\2:\3:[redacted]", masked)
    return masked


def redact_sensitive_text(text: str, redact_paths: bool = False) -> str:
    """Redact credentials, API keys, emails, and session material from diagnostic text."""
    if text is None:
        return ""
    redacted = str(text)
    redacted = _URL_CREDENTIALS.sub(r"\1[redacted]:[redacted]@", redacted)
    redacted = _AUTHORITY_CREDENTIALS.sub("[redacted]:[redacted]@", redacted)
    redacted = _COLON_PROXY_PATTERN.sub(r"\1:\2:\3:[redacted]", redacted)
    redacted = _TELEGRAM_BOT_PATTERN.sub(r"\1[redacted]", redacted)
    redacted = _API_KEY_PATTERN.sub("[redacted]", redacted)
    redacted = _SENSITIVE_ASSIGNMENT.sub(
        lambda match: f"{match.group(1)}{match.group(2)}[redacted]",
        redacted,
    )
    redacted = _EMAIL_PATTERN.sub("[REDACTED_EMAIL]", redacted)
    if redact_paths:
        redacted = _WINDOWS_PATH_PATTERN.sub("[REDACTED_PATH]", redacted)
    return redacted


def sanitize_error_message(error_msg: str) -> str:
    """
    Cleans raw technical exception strings, removing URLs, internal stack paths,
    and server error codes for safe end-user presentation.
    """
    if not error_msg:
        return "An error occurred. Please try again."

    cleaned = str(error_msg)
    upper_error = cleaned.upper()
    for code, friendly_message in FIREBASE_FRIENDLY_ERRORS.items():
        if code in upper_error:
            return friendly_message

    cleaned = re.sub(r'https?://[^\s]+', '', cleaned)
    cleaned = re.sub(r'for url:.*', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\d{3}\s+Server Error', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'<[^>]+>', '', cleaned)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    cleaned = re.sub(r'^Error:\s*', '', cleaned, flags=re.IGNORECASE).strip()
    cleaned = re.sub(r'[:<>\|`]+$', '', cleaned).strip()

    if not cleaned or cleaned.lower() in ('error', 'error:'):
        return "An error occurred. Please try again."

    return cleaned


def is_technical_error(error_msg: str) -> bool:
    """Determines if error string contains diagnostic stack trace technical details."""
    if not error_msg:
        return False
    
    technical_keywords = [
        "traceback", "exception", "connectionerror", "timeout",
        "httperror", "keyerror", "typeerror", "valueerror",
        "sqlite3", "pyqt5", "pyside6", "playwright"
    ]
    lower = error_msg.lower()
    return any(kw in lower for kw in technical_keywords)
