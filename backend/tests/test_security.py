import jwt
import pytest

from app.core.config import settings
from app.core.password_policy import check_password_policy
from app.core.security import (
    ACCESS_TOKEN,
    REFRESH_TOKEN,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    hashed = hash_password("Correct-Horse-42")
    assert hashed != "Correct-Horse-42"
    assert verify_password("Correct-Horse-42", hashed)
    assert not verify_password("wrong-password", hashed)


def test_password_hash_is_salted():
    assert hash_password("Same-Password-1") != hash_password("Same-Password-1")


def test_password_too_long_is_rejected():
    with pytest.raises(ValueError):
        hash_password("a" * 73)


def test_verify_password_with_garbage_hash_returns_false():
    assert verify_password("anything", "not-a-bcrypt-hash") is False


def test_access_token_roundtrip():
    token = create_access_token(user_id=7, token_version=3)
    data = decode_token(token, ACCESS_TOKEN)
    assert data is not None
    assert data.user_id == 7
    assert data.token_version == 3


def test_refresh_token_cannot_be_used_as_access_token():
    token, jti, _ = create_refresh_token(user_id=7)
    assert decode_token(token, ACCESS_TOKEN) is None
    data = decode_token(token, REFRESH_TOKEN)
    assert data is not None and data.jti == jti


def test_tampered_token_is_rejected():
    token = create_access_token(1, 0)
    assert decode_token(token[:-2] + "xx", ACCESS_TOKEN) is None


def test_token_signed_with_other_key_is_rejected():
    forged = jwt.encode(
        {"sub": "1", "type": ACCESS_TOKEN, "exp": 9999999999},
        "y" * 64,
        algorithm=settings.algorithm,
    )
    assert decode_token(forged, ACCESS_TOKEN) is None


def test_alg_none_token_is_rejected():
    forged = jwt.encode(
        {"sub": "1", "type": ACCESS_TOKEN, "exp": 9999999999}, key=None, algorithm="none"
    )
    assert decode_token(forged, ACCESS_TOKEN) is None


def test_token_without_expiration_is_rejected():
    forged = jwt.encode(
        {"sub": "1", "type": ACCESS_TOKEN}, settings.secret_key, algorithm=settings.algorithm
    )
    assert decode_token(forged, ACCESS_TOKEN) is None


@pytest.mark.parametrize("password", ["password123", "AZERTY123", "SmartConnect1"])
def test_common_passwords_are_rejected(password):
    with pytest.raises(ValueError):
        check_password_policy(password)


def test_password_containing_email_is_rejected():
    with pytest.raises(ValueError):
        check_password_policy("sara.benali-2026X", email="sara.benali@example.com")


def test_password_containing_name_is_rejected():
    with pytest.raises(ValueError):
        check_password_policy("Yassine-2026-xQ", full_name="Yassine Alaoui")


def test_reasonable_password_is_accepted():
    check_password_policy("t7#Lm9!vQx2$", email="a@b.com", full_name="Sara B")
