from threading import Lock
from typing import Any

from pymongo import MongoClient

from app.config import MONGODB_DATABASE, MONGODB_URL
from app.models.project import ensure_project_indexes
from app.models.task import ensure_task_indexes
from app.models.user import ensure_user_indexes

_client: MongoClient[Any] | None = None
_client_lock = Lock()
_indexed_database: str | None = None
_index_lock = Lock()


def get_database():
    global _client, _indexed_database
    with _client_lock:
        if _client is None:
            _client = MongoClient(MONGODB_URL, serverSelectionTimeoutMS=5000)
    database = _client[MONGODB_DATABASE]
    if _indexed_database != MONGODB_DATABASE:
        with _index_lock:
            if _indexed_database != MONGODB_DATABASE:
                ensure_user_indexes(database)
                ensure_project_indexes(database)
                ensure_task_indexes(database)
                _indexed_database = MONGODB_DATABASE
    return database


def close_database() -> None:
    global _client, _indexed_database
    with _client_lock:
        if _client is not None:
            _client.close()
            _client = None
            _indexed_database = None
