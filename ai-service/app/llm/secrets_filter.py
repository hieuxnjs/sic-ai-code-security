from __future__ import annotations

import re

_SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----[\s\S]+?-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{12,}", re.IGNORECASE),
    re.compile(
        r"(?i)\b(api[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret|password|passwd|secret)"
        r"(\s*[:=]\s*)(['\"]?)[A-Za-z0-9_./+=:-]{8,}\3"
    ),
)


def redact_secrets(text: str) -> str:
    """Redact high-confidence credentials before any content is sent to an LLM."""
    for pattern in _SECRET_PATTERNS:
        if pattern.pattern.startswith(r"(?i)"):
            text = pattern.sub(lambda match: f"{match.group(1)}{match.group(2)}[REDACTED]", text)
        else:
            text = pattern.sub("[REDACTED_SECRET]", text)
    return text
