from typing import Any

from pymongo import ASCENDING


def ensure_project_indexes(database: Any) -> None:
    database.projects.create_index([("owner_id", ASCENDING)])
    database.projects.create_index([("legacy_id", ASCENDING)], unique=True, sparse=True)
