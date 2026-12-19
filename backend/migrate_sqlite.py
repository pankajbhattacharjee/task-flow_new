import argparse
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

from app.models.project import ensure_project_indexes
from app.models.task import ensure_task_indexes
from app.models.user import ensure_user_indexes

load_dotenv(Path(__file__).resolve().parent / ".env")

STATUS_MAP = {
    "todo": "To Do",
    "doing": "In Progress",
    "done": "Completed",
}
PRIORITY_MAP = {
    "low": "Low",
    "medium": "Medium",
    "high": "High",
}


def username_for(email: str, user_id: int, users: dict[int, dict]) -> str:
    local = email.partition("@")[0].lower()
    base = re.sub(r"[^a-z0-9_.-]", "_", local)[:24]
    if len(base) < 3:
        base = f"user_{user_id}"[:32]
    candidate = base
    while any(
        existing["username"] == candidate and existing_id != user_id
        for existing_id, existing in users.items()
    ):
        candidate = f"{base[:24]}_{user_id}"
    return candidate


def migrate(sqlite_path: Path, database) -> dict[str, int]:
    if not sqlite_path.is_file():
        raise FileNotFoundError(f"SQLite database not found: {sqlite_path}")
    uri = f"{sqlite_path.resolve().as_uri()}?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = sqlite3.Row
    try:
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        if not {"users", "tasks"}.issubset(tables):
            raise RuntimeError("SQLite database must contain users and tasks tables.")

        source_users = connection.execute(
            "SELECT id, email, password_hash, created_at FROM users ORDER BY id"
        ).fetchall()
        user_fields = {
            row["id"]: {
                "first_name": "Existing",
                "last_name": "User",
                "username": username_for(row["email"], row["id"], {}),
                "email": row["email"].strip().lower(),
                "password_hash": row["password_hash"],
                "password_scheme": "scrypt",
                "created_at": row["created_at"] or datetime.now(timezone.utc).isoformat(),
                "legacy_id": f"sqlite-user-{row['id']}",
            }
            for row in source_users
        }
        usernames: dict[int, dict] = {}
        for user_id, fields in user_fields.items():
            fields["username"] = username_for(fields["email"], user_id, usernames)
            usernames[user_id] = fields

        ensure_user_indexes(database)
        ensure_project_indexes(database)
        ensure_task_indexes(database)

        user_ids = {}
        for user_id, fields in user_fields.items():
            database.users.update_one(
                {"legacy_id": fields["legacy_id"]},
                {"$setOnInsert": fields},
                upsert=True,
            )
            migrated = database.users.find_one({"legacy_id": fields["legacy_id"]})
            user_ids[user_id] = migrated["_id"]

        project_ids = {}
        for user_id, migrated_user_id in user_ids.items():
            legacy_project_id = f"sqlite-user-{user_id}"
            database.projects.update_one(
                {"legacy_id": legacy_project_id},
                {
                    "$setOnInsert": {
                        "name": "Imported Tasks",
                        "description": "Tasks imported from the previous SQLite TaskFlow database.",
                        "owner_id": migrated_user_id,
                        "start_date": None,
                        "end_date": None,
                        "status": "Active",
                        "created_at": datetime.now(timezone.utc).isoformat(),
                        "legacy_id": legacy_project_id,
                    }
                },
                upsert=True,
            )
            project_ids[user_id] = database.projects.find_one(
                {"legacy_id": legacy_project_id}
            )["_id"]

        source_tasks = connection.execute(
            "SELECT id, title, notes, priority, status, created_at, user_id FROM tasks ORDER BY id"
        ).fetchall()
        fallback_user_id = next(iter(user_ids), None)
        migrated_count = 0
        for row in source_tasks:
            owner_id = row["user_id"] if row["user_id"] in user_ids else fallback_user_id
            if owner_id is None:
                raise RuntimeError(
                    f"Task {row['id']} has no account to own it. Create/assign a user before migration."
                )
            try:
                status = STATUS_MAP[row["status"]]
                priority = PRIORITY_MAP[row["priority"]]
            except KeyError as exc:
                raise RuntimeError(
                    f"Task {row['id']} has unsupported {exc.args[0]} value {exc.args[1]!r}."
                ) from exc

            database.tasks.update_one(
                {"legacy_id": f"sqlite-task-{row['id']}"},
                {
                    "$setOnInsert": {
                        "title": row["title"],
                        "description": row["notes"] or "",
                        "project_id": project_ids[owner_id],
                        "assigned_user_id": None,
                        "created_by": user_ids[owner_id],
                        "priority": priority,
                        "status": status,
                        "due_date": None,
                        "created_at": row["created_at"] or datetime.now(timezone.utc).isoformat(),
                        "legacy_id": f"sqlite-task-{row['id']}",
                    }
                },
                upsert=True,
            )
            migrated_count += 1
        return {"users": len(user_ids), "tasks": migrated_count}
    finally:
        connection.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Copy TaskFlow SQLite users/tasks into MongoDB.")
    parser.add_argument(
        "--sqlite-path",
        default=os.getenv("TASKFLOW_DB", "taskflow.db"),
        type=Path,
    )
    parser.add_argument(
        "--mongo-uri",
        default=os.getenv("MONGODB_URL", "mongodb://127.0.0.1:27017"),
    )
    parser.add_argument(
        "--database",
        default=os.getenv("MONGODB_DATABASE", "taskflow"),
    )
    args = parser.parse_args()

    client = MongoClient(args.mongo_uri, serverSelectionTimeoutMS=5000)
    try:
        result = migrate(args.sqlite_path, client[args.database])
    finally:
        client.close()
    print(f"Migrated or retained {result['users']} users and {result['tasks']} tasks.")


if __name__ == "__main__":
    main()
