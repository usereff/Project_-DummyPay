"""Sanitize test reports before persisting or sharing them."""

import os
import re
from urllib.parse import quote, quote_plus


_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
_BEARER_RE = re.compile(r"(?i)\bBearer\s+\S+")
_JWT_RE = re.compile(
    r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
    r"(?:\.[A-Za-z0-9_-]+)?\b"
)
_SECRET_ASSIGNMENT_RE = re.compile(
    r"(?i)\b(password|passwd|token|secret|api[_-]?key|authorization|"
    r"cookie|session|email|phone|mobile|payment(?:[_ -]?details?)?|"
    r"card(?:[_ -]?number)?|cvv|cvc|"
    r"iban|account(?:[_ -]?number)?|routing(?:[_ -]?number)?|address|"
    r"username|user[_ -]?name|recipient(?:[_ -]?name)?)"
    r"(\s*[:=]\s*)(?:\"[^\"]*\"|'[^']*'|[^\s,;]+)"
)
_LONG_NUMBER_RE = re.compile(
    r"(?<!\w)(?!\d{4}-\d{2}-\d{2}(?:T|$|[\sZ]))"
    r"\+?(?=(?:\d[\d ().-]*){7,}\d)\d[\d ().-]*\d(?!\w)"
)
_USER_PATH_RE = re.compile(
    r"(?i)(\\users\\|/users/|/home/)([^\\/\s]+)"
)
_IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]){11,30}\b", re.I)
_PAYMENT_CARD_CONTEXT_RE = re.compile(
    r"(?i)\b(?:visa|mastercard|amex|american express|discover|"
    r"card ending in|last four digits?)\b.{0,32}"
)
_SENSITIVE_FIELD_RE = re.compile(
    r"(?i)(?:password|passwd|token|secret|api[_-]?key|authorization|"
    r"cookie|session|email|phone|mobile|payment|card|cvv|cvc|iban|account|"
    r"routing|address|username|user[_-]?name|recipient)"
)


def _configured_secrets():
    return [
        value for name, value in os.environ.items()
        if value and (
            name.startswith("DUMMYPAY_")
            or any(
                term in name.lower()
                for term in ("password", "token", "secret")
            )
        )
    ]


def _redact_text(value, secrets):
    for secret in sorted(secrets, key=len, reverse=True):
        variants = (secret, quote(secret, safe=""), quote_plus(secret))
        for variant in variants:
            if len(variant) < 4:
                value = re.sub(
                    rf"(?<!\w){re.escape(variant)}(?!\w)",
                    "[REDACTED]",
                    value,
                )
            else:
                value = value.replace(variant, "[REDACTED]")

    value = _EMAIL_RE.sub("[REDACTED_EMAIL]", value)
    value = _BEARER_RE.sub("Bearer [REDACTED]", value)
    value = _JWT_RE.sub("[REDACTED_TOKEN]", value)
    value = _SECRET_ASSIGNMENT_RE.sub(r"\1\2[REDACTED]", value)
    value = _USER_PATH_RE.sub(r"\1[REDACTED_USER]", value)
    value = _IBAN_RE.sub("[REDACTED_ACCOUNT]", value)
    value = _PAYMENT_CARD_CONTEXT_RE.sub("[REDACTED_PAYMENT]", value)
    return _LONG_NUMBER_RE.sub("[REDACTED_NUMBER]", value)


def sanitize_report_data(value, secrets=None):
    """Redact configured credentials and common personal-data formats."""

    secrets = _configured_secrets() if secrets is None else secrets
    if isinstance(value, dict):
        return {
            key: (
                "[REDACTED]"
                if isinstance(key, str) and _SENSITIVE_FIELD_RE.search(key)
                else sanitize_report_data(item, secrets)
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [sanitize_report_data(item, secrets) for item in value]
    if isinstance(value, str):
        return _redact_text(value, secrets)
    return value
