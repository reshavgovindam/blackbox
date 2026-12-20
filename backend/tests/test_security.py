import pytest

from app.core.security import (
    generate_session_token,
    hash_password,
    hash_session_token,
    verify_password,
)


def test_password_is_hashed():
    password = "blackbox-test-password"
    result = hash_password(password)

    assert result != password
    assert result.startswith("$argon2id$")


def test_valid_password():
    password = "blackbox-test-password"

    assert verify_password(
        password,
        hash_password(password),
    )


def test_wrong_password():
    result = hash_password("blackbox-test-password")

    assert not verify_password(
        "incorrect-password",
        result,
    )


def test_short_password_rejected():
    with pytest.raises(ValueError):
        hash_password("short")


def test_invalid_hash_rejected():
    assert not verify_password(
        "blackbox-test-password",
        "invalid-hash",
    )


def test_password_hashes_use_unique_salts():
    password = "blackbox-test-password"

    assert hash_password(password) != hash_password(password)


def test_session_tokens_are_unique():
    assert generate_session_token() != generate_session_token()


def test_session_token_hash():
    token = generate_session_token()
    result = hash_session_token(token)

    assert len(result) == 64
    assert result != token
    assert result == hash_session_token(token)
