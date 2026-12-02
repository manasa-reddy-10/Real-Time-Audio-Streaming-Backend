from typing import Optional


def verify_clerk_jwt(token: str) -> Optional[dict]:
    """
    Temporary mock verifier for LT-05 local practice.

    This does NOT perform real JWT signature verification.
    """

    if not token:
        return None

    if token == "valid-test-token":
        return {
            "user_id": "test-user-123",
            "authenticated": True,
        }

    return None
