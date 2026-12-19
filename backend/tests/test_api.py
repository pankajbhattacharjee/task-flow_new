import hashlib
import os
import sqlite3

os.environ.setdefault("JWT_SECRET", "test-secret-key-with-at-least-thirty-two-characters")

import mongomock
import pytest
from fastapi.testclient import TestClient

from app.database import get_database
from app.main import app
from app.models.project import ensure_project_indexes
from app.models.task import ensure_task_indexes
from app.models.user import ensure_user_indexes
from migrate_sqlite import migrate


@pytest.fixture
def api():
    database = mongomock.MongoClient().taskflow_test
    ensure_user_indexes(database)
    ensure_project_indexes(database)
    ensure_task_indexes(database)
    app.dependency_overrides[get_database] = lambda: database
    with TestClient(app) as client:
        yield client, database
    app.dependency_overrides.clear()


def register(client: TestClient, email: str, username: str):
    return client.post(
        "/api/auth/register",
        json={
            "first_name": "Test",
            "last_name": "User",
            "username": username,
            "email": email,
            "password": "secure-test-password",
        },
    )


def create_project(client: TestClient, name: str = "Assessment"):
    return client.post(
        "/api/projects",
        json={
            "name": name,
            "start_date": "2026-01-01",
            "end_date": "2026-12-31",
            "status": "Active",
        },
    )


def test_registration_duplicate_account_and_invalid_login(api):
    client, _ = api
    created = register(client, "student@example.test", "student")
    assert created.status_code == 201
    assert "password_hash" not in created.json()

    duplicate_email = register(client, "student@example.test", "another")
    assert duplicate_email.status_code == 409
    duplicate_username = register(client, "other@example.test", "student")
    assert duplicate_username.status_code == 409

    invalid_login = client.post(
        "/api/auth/login",
        json={"email": "student@example.test", "password": "incorrect-password"},
    )
    assert invalid_login.status_code == 401


def test_original_task_board_requests_remain_supported(api):
    client, _ = api
    legacy_register = client.post(
        "/api/auth/register",
        json={"email": "legacy-ui@example.test", "password": "secure-test-password"},
    )
    assert legacy_register.status_code == 201

    created_task = client.post(
        "/api/tasks",
        json={
            "title": "Task from old board",
            "notes": "Original notes field",
            "priority": "high",
            "status": "doing",
        },
    )
    assert created_task.status_code == 201
    assert created_task.json()["description"] == "Original notes field"
    assert created_task.json()["priority"] == "High"
    assert created_task.json()["status"] == "In Progress"


def test_project_owner_restrictions_and_assignee_status_only_updates(api):
    owner_client, _ = api
    assert register(owner_client, "owner@example.test", "owner").status_code == 201
    project = create_project(owner_client).json()

    assignee_client = TestClient(app)
    assert register(assignee_client, "assignee@example.test", "assignee").status_code == 201
    assignee = assignee_client.get("/api/auth/me").json()

    created_task = owner_client.post(
        "/api/tasks",
        json={
            "title": "Write report",
            "project_id": project["id"],
            "assigned_user_id": assignee["id"],
            "due_date": "2026-08-01",
        },
    )
    assert created_task.status_code == 201
    task_id = created_task.json()["id"]
    assigned_tasks = owner_client.get(
        "/api/tasks",
        params={"assigned_user_id": assignee["id"]},
    )
    assert [task["id"] for task in assigned_tasks.json()] == [task_id]

    assert assignee_client.patch(
        f"/api/tasks/{task_id}",
        json={"status": "In Progress"},
    ).status_code == 200
    assert assignee_client.patch(
        f"/api/tasks/{task_id}",
        json={"title": "Changed title"},
    ).status_code == 403
    assert assignee_client.delete(f"/api/tasks/{task_id}").status_code == 403

    outsider_client = TestClient(app)
    assert register(outsider_client, "outsider@example.test", "outsider").status_code == 201
    assert outsider_client.patch(
        f"/api/projects/{project['id']}",
        json={"name": "Not mine"},
    ).status_code == 404
    assert outsider_client.delete(f"/api/projects/{project['id']}").status_code == 404
    assert outsider_client.post(
        "/api/tasks",
        json={"title": "Forbidden", "project_id": project["id"]},
    ).status_code == 404

    dashboard = assignee_client.get("/api/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["total_tasks_assigned"] == 1
    assert dashboard.json()["in_progress"] == 1
    assert dashboard.json()["recent_tasks"][0]["project_name"] == "Assessment"
    listed_users = assignee_client.get("/api/users")
    assert listed_users.status_code == 200
    assert all("password_hash" not in item for item in listed_users.json())

    owner_update = owner_client.patch(
        f"/api/tasks/{task_id}",
        json={"title": "Final report", "priority": "Critical"},
    )
    assert owner_update.status_code == 200
    assert owner_update.json()["title"] == "Final report"
    assert owner_client.delete(f"/api/tasks/{task_id}").status_code == 204
    assert owner_client.delete(f"/api/projects/{project['id']}").status_code == 204


def test_due_date_validation_and_task_search_filters(api):
    client, _ = api
    assert register(client, "searcher@example.test", "searcher").status_code == 201
    project = create_project(client).json()

    invalid_range = client.post(
        "/api/tasks",
        json={
            "title": "Outside project dates",
            "project_id": project["id"],
            "due_date": "2027-01-01",
        },
    )
    assert invalid_range.status_code == 422

    invalid_format = client.post(
        "/api/tasks",
        json={
            "title": "Bad date",
            "project_id": project["id"],
            "due_date": "not-a-date",
        },
    )
    assert invalid_format.status_code == 422

    first = client.post(
        "/api/tasks",
        json={
            "title": "Research summary",
            "description": "prepare the final rubric",
            "project_id": project["id"],
            "priority": "High",
            "status": "In Progress",
            "due_date": "2026-06-01",
        },
    )
    second = client.post(
        "/api/tasks",
        json={
            "title": "Build prototype",
            "project_id": project["id"],
            "priority": "Low",
            "status": "To Do",
            "due_date": "2026-06-02",
        },
    )
    assert first.status_code == second.status_code == 201

    searched = client.get("/api/tasks", params={"search": "RUBRIC"})
    assert [task["title"] for task in searched.json()] == ["Research summary"]
    filtered = client.get(
        "/api/tasks",
        params={"project_id": project["id"], "status": "To Do", "priority": "Low"},
    )
    assert [task["title"] for task in filtered.json()] == ["Build prototype"]


def test_sqlite_migration_is_repeatable_and_upgrades_scrypt_on_login(api, tmp_path):
    client, database = api
    sqlite_path = tmp_path / "legacy.db"
    connection = sqlite3.connect(sqlite_path)
    salt = b"0123456789abcdef"
    digest = hashlib.scrypt(
        b"legacy-password",
        salt=salt,
        n=2**14,
        r=8,
        p=1,
        dklen=64,
    )
    connection.executescript(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            email TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE tasks (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            notes TEXT NOT NULL,
            priority TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            user_id INTEGER
        );
        """
    )
    connection.execute(
        "INSERT INTO users VALUES (?, ?, ?, ?)",
        (1, "legacy@example.test", f"{salt.hex()}${digest.hex()}", "2025-01-01"),
    )
    connection.execute(
        "INSERT INTO tasks VALUES (?, ?, ?, ?, ?, ?, ?)",
        (4, "Old task", "Old notes", "medium", "todo", "2025-01-02", 1),
    )
    connection.commit()
    connection.close()

    assert migrate(sqlite_path, database) == {"users": 1, "tasks": 1}
    assert migrate(sqlite_path, database) == {"users": 1, "tasks": 1}
    assert database.users.count_documents({}) == 1
    assert database.tasks.count_documents({}) == 1

    login_response = client.post(
        "/api/auth/login",
        json={"email": "legacy@example.test", "password": "legacy-password"},
    )
    assert login_response.status_code == 200
    migrated_user = database.users.find_one({"email": "legacy@example.test"})
    assert migrated_user["password_scheme"] == "bcrypt"
    imported_tasks = client.get("/api/tasks")
    assert imported_tasks.status_code == 200
    assert imported_tasks.json()[0]["title"] == "Old task"
