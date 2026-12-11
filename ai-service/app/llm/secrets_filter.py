"""Lọc chuỗi giống bí mật trước khi gửi code ra LLM bên ngoài (yêu cầu riêng tư trong docs/01).

Thay giá trị bằng ``"<REDACTED>"`` nhưng giữ nguyên cấu trúc code để LLM vẫn hiểu được hàm.
Đây là bộ lọc theo mẫu (regex) nên chỉ giảm rủi ro, không đảm bảo bắt hết.
"""

from __future__ import annotations

import re

REDACTED = "<REDACTED>"

# (tên, mẫu) — nhóm "v" là phần bị thay
_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private_key", re.compile(r"(?P<v>-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----)")),
    ("aws_access_key", re.compile(r"(?P<v>\b(?:AKIA|ASIA)[0-9A-Z]{16}\b)")),
    ("google_api_key", re.compile(r"(?P<v>\bAIza[0-9A-Za-z_\-]{35}\b)")),
    ("github_token", re.compile(r"(?P<v>\bgh[pousr]_[0-9A-Za-z]{36,}\b)")),
    ("slack_token", re.compile(r"(?P<v>\bxox[abprs]-[0-9A-Za-z\-]{10,}\b)")),
    ("openai_like_key", re.compile(r"(?P<v>\bsk-[A-Za-z0-9_\-]{16,}\b)")),
    ("jwt", re.compile(r"(?P<v>\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\b)")),
    # user:password@host trong chuỗi kết nối
    ("url_credentials", re.compile(r"(?P<pre>[a-zA-Z][a-zA-Z0-9+.\-]*://[^\s:/@'\"]+:)(?P<v>[^\s@'\"]+)(?=@)")),
    # password = "...", api_key: '...', "secret": "..."
    (
        "assignment",
        re.compile(
            r"""(?P<pre>(?i:[\w.\-]*(?:password|passwd|pwd|secret|api[_\-]?key|access[_\-]?key|auth[_\-]?token|token|credential)[\w.\-]*)["']?\s*(?:=|:|=>)\s*[rbfu]?["'])(?P<v>[^"'\n]{4,})(?=["'])"""
        ),
    ),
]


def redact_secrets(code: str) -> tuple[str, list[str]]:
    """Trả (code đã lọc, danh sách loại bí mật đã thay)."""
    found: list[str] = []
    out = code
    for name, pat in _PATTERNS:
        def _sub(m: re.Match[str]) -> str:
            if m.group("v") == REDACTED:
                return m.group(0)
            found.append(name)
            pre = m.groupdict().get("pre") or ""
            return pre + REDACTED

        out = pat.sub(_sub, out)
    return out, found
