from __future__ import annotations

import re
from dataclasses import dataclass

_PRIVATE_KEY = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
    re.DOTALL,
)
_URL_CREDENTIAL = re.compile(r"(?i)(://)[^/\s:@]+:[^/\s@]+@")
_AUTH_HEADER = re.compile(r"(?i)\b(authorization\s*:\s*(?:bearer|basic)\s+)[A-Za-z0-9._~+/-]+=*")
_BEARER_TOKEN = re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9._~+/-]{12,}=*")
_SENSITIVE_KEYWORD = re.compile(
    r"password|passwd|pwd|secret|private[_-]?key|api[_-]?key|access[_-]?key|"
    r"access[_-]?token|refresh[_-]?token|client[_-]?secret|session[_-]?token|"
    r"connection[_-]?string|cookie|authorization",
    re.IGNORECASE,
)
_AWS_ACCESS_KEY = re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")
_GITHUB_TOKEN = re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")
_GITLAB_TOKEN = re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b")
_SLACK_TOKEN = re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")
_NPM_TOKEN = re.compile(r"\bnpm_[A-Za-z0-9]{30,}\b")
_PYPI_TOKEN = re.compile(r"\bpypi-[A-Za-z0-9_-]{30,}\b")
_GOOGLE_API_KEY = re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")
_GOOGLE_OAUTH_TOKEN = re.compile(r"\bya29\.[0-9A-Za-z_-]{20,}\b")
_MODEL_API_KEY = re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")
_JWT = re.compile(r"\beyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\b")
_EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_IPV4 = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")


@dataclass(frozen=True)
class SanitizationResult:
    text: str
    redaction_counts: dict[str, int]


def _redact_credential_assignments(text: str) -> tuple[str, int]:
    output: list[str] = []
    redaction_count = 0
    for line in text.splitlines(keepends=True):
        cursor = 0
        search_at = 0
        while match := _SENSITIVE_KEYWORD.search(line, search_at):
            start = match.start()
            end = match.end()
            before = line[start - 1] if start else ""
            after = line[end] if end < len(line) else ""
            if (
                (before.isalnum() and not match.group(0)[0].isupper())
                or (after.isalnum() and not after.isupper())
            ):
                search_at = end
                continue

            key_end = end
            while key_end < len(line) and (
                line[key_end].isalnum() or line[key_end] in {"_", ".", "-"}
            ):
                key_end += 1
            if key_end < len(line) and line[key_end] in {"'", '"'}:
                key_end += 1

            value_start = key_end
            while value_start < len(line) and line[value_start].isspace():
                value_start += 1
            if value_start >= len(line) or line[value_start] not in {":", "="}:
                search_at = end
                continue
            value_start += 1
            while value_start < len(line) and line[value_start].isspace():
                value_start += 1
            if "<REDACTED:" in line[value_start:value_start + 40]:
                search_at = max(end, value_start + 1)
                continue

            quote = line[value_start] if line[value_start:value_start + 1] in {"'", '"'} else ""
            value_end = value_start + (1 if quote else 0)
            escaped = False
            while value_end < len(line):
                character = line[value_end]
                if character in "\r\n":
                    break
                if quote:
                    if character == quote and not escaped:
                        value_end += 1
                        break
                    escaped = character == "\\" and not escaped
                    if character != "\\":
                        escaped = False
                elif character in {"'", '"'}:
                    break
                value_end += 1
            if value_end == value_start:
                search_at = end
                continue

            output.append(line[cursor:value_start])
            output.append(f'{quote}<REDACTED:credential>{quote}' if quote else "<REDACTED:credential>")
            cursor = value_end
            search_at = value_end
            redaction_count += 1
        output.append(line[cursor:])
    return "".join(output), redaction_count


def sanitize_content(text: str) -> SanitizationResult:
    """Redact common credential and personal-data patterns before external use."""
    counts: dict[str, int] = {}

    def replace(pattern: re.Pattern, label: str, replacement: str, value: str) -> str:
        redacted, count = pattern.subn(replacement, value)
        if count:
            counts[label] = counts.get(label, 0) + count
        return redacted

    sanitized = replace(_PRIVATE_KEY, "private_key", "<REDACTED:private-key>", text)
    sanitized = replace(_URL_CREDENTIAL, "url_credential", r"\1<REDACTED-url-credential>@", sanitized)
    sanitized = replace(_AUTH_HEADER, "authorization", r"\1<REDACTED:token>", sanitized)
    sanitized = replace(_BEARER_TOKEN, "bearer_token", r"\1<REDACTED:token>", sanitized)

    sanitized, assignment_redactions = _redact_credential_assignments(sanitized)
    if assignment_redactions:
        counts["credential_assignment"] = assignment_redactions

    for pattern, label in (
        (_AWS_ACCESS_KEY, "cloud_access_key"),
        (_GITHUB_TOKEN, "github_token"),
        (_GITLAB_TOKEN, "gitlab_token"),
        (_SLACK_TOKEN, "messaging_token"),
        (_NPM_TOKEN, "npm_token"),
        (_PYPI_TOKEN, "pypi_token"),
        (_GOOGLE_API_KEY, "google_api_key"),
        (_GOOGLE_OAUTH_TOKEN, "google_oauth_token"),
        (_MODEL_API_KEY, "model_api_key"),
        (_JWT, "jwt"),
        (_EMAIL, "email"),
        (_IPV4, "ipv4_address"),
    ):
        sanitized = replace(pattern, label, f"<REDACTED:{label}>", sanitized)

    residual_patterns = (
        _PRIVATE_KEY, _URL_CREDENTIAL, _AUTH_HEADER, _BEARER_TOKEN, _AWS_ACCESS_KEY,
        _GITHUB_TOKEN, _GITLAB_TOKEN, _SLACK_TOKEN, _NPM_TOKEN, _PYPI_TOKEN,
        _GOOGLE_API_KEY, _GOOGLE_OAUTH_TOKEN, _MODEL_API_KEY, _JWT, _EMAIL, _IPV4,
    )
    if any(pattern.search(sanitized) for pattern in residual_patterns):
        raise ValueError("A credential-like value could not be sanitized; external processing was blocked.")
    residual_assignments, residual_count = _redact_credential_assignments(sanitized)
    if residual_count or residual_assignments != sanitized:
        raise ValueError("A credential-like value could not be sanitized; external processing was blocked.")
    return SanitizationResult(text=sanitized, redaction_counts=counts)
