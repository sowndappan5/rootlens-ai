import pytest

from rootlens.project_analysis import (
    ApprovedProjectFile,
    ProjectInputError,
    validate_and_sanitize_files,
)
from rootlens.security import sanitize_content


def test_sanitizer_redacts_common_credentials_and_personal_data():
    raw = (
        'API_KEY="key-should-not-leave" AWS_SECRET_ACCESS_KEY="aws-secret-value" Authorization: Bearer '
        'eyJabcdefgh.ijklmnop.qrstuvwx alice@example.com 192.168.1.20 '
        '"clientSecret":"camel-case-secret-value"'
    )
    result = sanitize_content(raw)
    assert "key-should-not-leave" not in result.text
    assert "aws-secret-value" not in result.text
    assert "camel-case-secret-value" not in result.text
    assert "eyJabcdefgh.ijklmnop.qrstuvwx" not in result.text
    assert "alice@example.com" not in result.text
    assert "192.168.1.20" not in result.text
    assert result.redaction_counts["credential_assignment"] == 3
    assert sanitize_content(result.text).text == result.text
    assert sanitize_content(result.text).redaction_counts == {}


def test_private_key_block_and_url_password_are_redacted():
    raw = (
        "https://deploy-user:very-secret@service.internal/api\n"
        "-----BEGIN PRIVATE KEY-----\nprivate-key-bytes\n-----END PRIVATE KEY-----"
    )
    result = sanitize_content(raw)
    assert "very-secret" not in result.text
    assert "private-key-bytes" not in result.text
    assert result.redaction_counts == {"private_key": 1, "url_credential": 1}


def test_standalone_provider_tokens_are_redacted():
    slack_token = "-".join(("xoxb", "123456789012", "abcdefghijklmnopqrstuvwxyz"))  # noqa: FLY002
    raw = (
        "AKIA1234567890ABCDEF ghp_abcdefghijklmnopqrstuvwxyz "
        "glpat-abcdefghijklmnopqrstuvwxyz1234 "
        f"{slack_token} "
        "npm_abcdefghijklmnopqrstuvwxyz1234567890 "
        "pypi-abcdefghijklmnopqrstuvwxyz123456789012 "
        "AIza123456789012345678901234567890123456 "
        "ya29.abcdefghijklmnopqrstuvwxyz012345 "
        "sk-proj-abcdefghijklmnopqrstuvwxyz012345 "
        "eyJabcdefgh.ijklmnop.qrstuvwx"
    )
    result = sanitize_content(raw)
    for token in (
        "AKIA1234567890ABCDEF",
        "ghp_abcdefghijklmnopqrstuvwxyz",
        "glpat-abcdefghijklmnopqrstuvwxyz1234",
        slack_token,
        "npm_abcdefghijklmnopqrstuvwxyz1234567890",
        "pypi-abcdefghijklmnopqrstuvwxyz123456789012",
        "AIza123456789012345678901234567890123456",
        "ya29.abcdefghijklmnopqrstuvwxyz012345",
        "sk-proj-abcdefghijklmnopqrstuvwxyz012345",
        "eyJabcdefgh.ijklmnop.qrstuvwx",
    ):
        assert token not in result.text
    assert len(result.redaction_counts) == 10


@pytest.mark.parametrize(
    "path",
    [
        "repo/../outside.py",
        "repo/.env",
        "repo/.git/config",
        "repo/node_modules/package/index.js",
        "repo/secrets/credentials.json",
        "repo/keys/signing.pem",
    ],
)
def test_server_rejects_sensitive_or_traversing_approved_paths(path):
    with pytest.raises(ProjectInputError):
        validate_and_sanitize_files([ApprovedProjectFile(path=path, content="data")])
