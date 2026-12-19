import hashlib
import hmac
import secrets
import time
from typing import Any

import bcrypt
from fastapi import HTTPException, Request, status
from jose import JWTError, jwt

from app.config import JWT_EXPIRES_MINUTES, JWT_SECRET

JWT_ALGORITHM = "HS256"
SCRYPT_N = 2**14
DUMMY_PASSWORD_HASH = bcrypt.hashpw(
    b"not-a-real-user-password",
    bcrypt.gensalt(),
)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, stored_hash: str, scheme: str) -> bool:
    if scheme == "bcrypt":
        try:
            return bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("ascii"))
        except (ValueError, TypeError):
            return False
    if scheme != "scrypt":
        return False
    try:
        salt_hex, digest_hex = stored_hash.split("$")
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    if len(salt) != 16 or len(expected) != 64:
        return False
    actual = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=8,
        p=1,
        dklen=len(expected),
    )
    return hmac.compare_digest(actual, expected)


def create_access_token(user_id: str) -> str:
    now = int(time.time())
    return jwt.encode(
        {"sub": user_id, "iat": now, "exp": now + JWT_EXPIRES_MINUTES * 60},
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )


def token_from_request(request: Request) -> str | None:
    cookie_token = request.cookies.get("taskflow_session")
    if cookie_token:
        return cookie_token
    authorization = request.headers.get("authorization", "")
    scheme, _, value = authorization.partition(" ")
    if scheme.lower() == "bearer" and value:
        return value
    return None


def user_id_from_token(token: str) -> str:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Please sign in.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
        )
        subject = payload.get("sub")
        if not isinstance(subject, str):
            raise unauthorized
        return subject
    except JWTError as exc:
        raise unauthorized from exc


def verify_legacy_password(password: str, stored_hash: str) -> bool:
    return verify_password(password, stored_hash, "scrypt")
