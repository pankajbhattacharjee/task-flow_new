from typing import Any

from pymongo import ASCENDING


def ensure_user_indexes(database: Any) -> None:
    database.users.create_index([("email", ASCENDING)], unique=True)
    database.users.create_index([("username", ASCENDING)], unique=True)
    database.users.create_index([("legacy_id", ASCENDING)], unique=True, sparse=True)


def public_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(user["_id"]),
        "first_name": user["first_name"],
        "last_name": user["last_name"],
        "username": user["username"],
        "email": user["email"],
        "created_at": user["created_at"],
    }
