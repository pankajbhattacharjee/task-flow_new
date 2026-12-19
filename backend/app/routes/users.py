from typing import Any

from fastapi import APIRouter, Depends

from app.database import get_database
from app.dependencies import get_current_user
from app.models.user import public_user

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("")
def list_users(
    _current_user: dict[str, Any] = Depends(get_current_user),
    database: Any = Depends(get_database),
):
    users = database.users.find({}, {"password_hash": 0, "password_scheme": 0})
    return [public_user(user) for user in users.sort("username", 1)]
