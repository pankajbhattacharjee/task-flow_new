import re
import secrets
from datetime import datetime, timezone
from typing import Any

import bcrypt
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pymongo.errors import DuplicateKeyError

from app.config import COOKIE_SECURE, JWT_EXPIRES_MINUTES, SESSION_COOKIE
from app.database import get_database
from app.dependencies import get_current_user
from app.models.user import public_user
from app.schemas.auth import LoginInput, RegisterInput, UserRead
from app.utils.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["authentication"])


def set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=JWT_EXPIRES_MINUTES * 60,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(
    credentials: RegisterInput,
    response: Response,
    database: Any = Depends(get_database),
):
    local_part = credentials.email.partition("@")[0]
    username = credentials.username or re.sub(r"[^a-zA-Z0-9_.-]", "_", local_part).lower()
    if len(username) < 3:
        username = f"user_{username}".ljust(3, "_")
    if credentials.username is None and database.users.find_one({"username": username}):
        username = f"{username[:25]}_{secrets.token_hex(3)}"

    user = {
        "first_name": credentials.first_name or "TaskFlow",
        "last_name": credentials.last_name or "User",
        "username": username,
        "email": credentials.email,
        "password_hash": hash_password(credentials.password),
        "password_scheme": "bcrypt",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        result = database.users.insert_one(user)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this username or email already exists.",
        ) from exc
    user["_id"] = result.inserted_id
    set_auth_cookie(response, create_access_token(str(result.inserted_id)))
    return public_user(user)


@router.post("/login", response_model=UserRead)
def login(
    credentials: LoginInput,
    response: Response,
    database: Any = Depends(get_database),
):
    identifier = (credentials.username or credentials.email or "").strip().lower()
    user = database.users.find_one(
        {"$or": [{"email": identifier}, {"username": identifier}]}
    )
    if user is None:
        try:
            bcrypt.checkpw(credentials.password.encode("utf-8"), DUMMY_PASSWORD_HASH)
        except ValueError:
            pass
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )

    scheme = user.get("password_scheme", "scrypt")
    if not verify_password(credentials.password, user.get("password_hash", ""), scheme):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )

    if scheme == "scrypt":
        database.users.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "password_hash": hash_password(credentials.password),
                    "password_scheme": "bcrypt",
                }
            },
        )
    set_auth_cookie(response, create_access_token(str(user["_id"])))
    return public_user(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response):
    response.delete_cookie(
        SESSION_COOKIE,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


@router.get("/me", response_model=UserRead)
def get_me(user: dict[str, Any] = Depends(get_current_user)):
    return public_user(user)
