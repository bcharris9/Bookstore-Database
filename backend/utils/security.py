"""Password hashing and verification helpers."""

import os

import bcrypt

# Allow tuning bcrypt cost via env. Default to 8 rounds for faster production
# registration; bump via BCRYPT_ROUNDS env var when security requirements are
# higher.


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt and return a utf-8 string."""
    # bcrypt requires bytes → output is also bytes, so decode to store as string
    # 10 Rounds to acheive a registration time of ~100ms
    # In production more round would be used but this is running on an m1 macbook pro so we keep it low for now
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=10))
    return hashed.decode("utf-8")


def verify_password(password: str, stored_hash: str) -> bool:
    """Check a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8"))
    except Exception:
        return False
