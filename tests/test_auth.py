
from app.auth.jwt import verify_clerk_jwt


def test_valid_token_returns_user() -> None:
    user = verify_clerk_jwt("valid-test-token")

    assert user is not None
    assert user["user_id"] == "test-user-123"
    assert user["authenticated"] is True


def test_invalid_token_returns_none() -> None:
    user = verify_clerk_jwt("wrong-token")

    assert user is None


def test_empty_token_returns_none() -> None:
    user = verify_clerk_jwt("")

    assert user is None

