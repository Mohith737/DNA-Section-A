from __future__ import annotations

from typing import cast

from passlib.context import CryptContext

# Use PBKDF2 to avoid bcrypt backend issues in some environments.
_pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def hash_password(plain: str) -> str:
    return cast(str, _pwd_context.hash(plain))


def verify_password(plain: str, hashed: str) -> bool:
    return cast(bool, _pwd_context.verify(plain, hashed))
