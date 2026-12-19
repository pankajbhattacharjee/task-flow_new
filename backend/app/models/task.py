from typing import Any

from pymongo import ASCENDING, DESCENDING


def ensure_task_indexes(database: Any) -> None:
    database.tasks.create_index(
        [("project_id", ASCENDING), ("created_at", DESCENDING)]
    )
    database.tasks.create_index(
        [("assigned_user_id", ASCENDING), ("status", ASCENDING)]
    )
    database.tasks.create_index([("legacy_id", ASCENDING)], unique=True, sparse=True)
