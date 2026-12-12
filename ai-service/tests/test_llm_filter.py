from app.llm.secrets_filter import redact_secrets


def test_redacts_assignment_and_bearer_secrets():
    source = "password = 'super-secret-value-123'\nAuthorization: Bearer abcdefghijklmnop12345"
    redacted = redact_secrets(source)
    assert "super-secret-value-123" not in redacted
    assert "abcdefghijklmnop12345" not in redacted
    assert redacted.count("[REDACTED") == 2


def test_redacts_known_token_formats_and_private_keys():
    source = (
        "token=ghp_abcdefghijklmnopqrstuvwxyz123456\n"
        "-----BEGIN PRIVATE KEY-----\nprivate-material\n-----END PRIVATE KEY-----"
    )
    redacted = redact_secrets(source)
    assert "ghp_abcdefghijklmnopqrstuvwxyz123456" not in redacted
    assert "private-material" not in redacted


def test_preserves_non_secret_code():
    source = "def add(a, b):\n    return a + b"
    assert redact_secrets(source) == source
