import re
from datetime import date, datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import DESCENDING

from app.database import get_database
from app.dependencies import get_current_user
from app.schemas.task import TaskCreate, TaskPriority, TaskRead, TaskStatus, TaskUpdate
from app.utils.ids import object_id

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def serialize_task(
    task: dict[str, Any],
    project_name: str | None = None,
) -> dict[str, Any]:
    return {
        "id": str(task["_id"]),
        "title": task["title"],
        "description": task.get("description", ""),
        "project_id": str(task["project_id"]),
        "project_name": project_name,
        "assigned_user_id": (
            str(task["assigned_user_id"]) if task.get("assigned_user_id") else None
        ),
        "created_by": str(task["created_by"]),
        "priority": task["priority"],
        "status": task["status"],
        "due_date": task.get("due_date"),
        "created_at": task["created_at"],
    }


def project_for_task(database: Any, task: dict[str, Any]):
    project = database.projects.find_one({"_id": task["project_id"]})
    if project is None:
        raise HTTPException(status_code=404, detail="Task project not found.")
    return project


def task_access(database: Any, task: dict[str, Any], user: dict[str, Any]):
    project = project_for_task(database, task)
    is_owner = project["owner_id"] == user["_id"]
    is_assignee = task.get("assigned_user_id") == user["_id"]
    if not is_owner and not is_assignee:
        raise HTTPException(status_code=404, detail="Task not found.")
    return project, is_owner


def validate_due_date(due_date: date | None, project: dict[str, Any]) -> None:
    if due_date is None:
        return
    start_date = project.get("start_date")
    end_date = project.get("end_date")
    if start_date and due_date < date.fromisoformat(start_date):
        raise HTTPException(
            status_code=422,
            detail="Due date cannot be before the project start date.",
        )
    if end_date and due_date > date.fromisoformat(end_date):
        raise HTTPException(
            status_code=422,
            detail="Due date cannot be after the project end date.",
        )


def visible_task_filter(database: Any, user: dict[str, Any]) -> dict[str, Any]:
    owned_project_ids = [
        project["_id"]
        for project in database.projects.find(
            {"owner_id": user["_id"]},
            {"_id": 1},
        )
    ]
    return {
        "$or": [
            {"project_id": {"$in": owned_project_ids}},
            {"assigned_user_id": user["_id"]},
        ]
    }


def load_task_with_project(database: Any, task: dict[str, Any]):
    project = database.projects.find_one({"_id": task["project_id"]})
    return serialize_task(task, project.get("name") if project else None)


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(
    task: TaskCreate,
    user: dict[str, Any] = Depends(get_current_user),
    database: Any = Depends(get_database),
):
    if task.project_id is not None:
        project = database.projects.find_one(
            {"_id": object_id(task.project_id, "project ID"), "owner_id": user["_id"]}
        )
    else:
        legacy_project_id = f"legacy-user-{user['_id']}"
        database.projects.update_one(
            {"legacy_id": legacy_project_id},
            {
                "$setOnInsert": {
                    "name": "My Tasks",
                    "description": "Personal tasks created from the original TaskFlow board.",
                    "owner_id": user["_id"],
                    "start_date": None,
                    "end_date": None,
                    "status": "Active",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "legacy_id": legacy_project_id,
                }
            },
            upsert=True,
        )
        project = database.projects.find_one({"legacy_id": legacy_project_id})
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    if task.assigned_user_id:
        assigned_id = object_id(task.assigned_user_id, "assigned user ID")
        if database.users.find_one({"_id": assigned_id}, {"_id": 1}) is None:
            raise HTTPException(status_code=422, detail="Assigned user does not exist.")
    else:
        assigned_id = None
    validate_due_date(task.due_date, project)

    document = task.model_dump(
        mode="json",
        exclude={"project_id", "assigned_user_id", "notes"},
    )
    document["description"] = task.description or task.notes or ""
    document.update(
        {
            "project_id": project["_id"],
            "assigned_user_id": assigned_id,
            "created_by": user["_id"],
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
    )
    result = database.tasks.insert_one(document)
    document["_id"] = result.inserted_id
    return load_task_with_project(database, document)


@router.get("", response_model=list[TaskRead])
def list_tasks(
    search: str | None = Query(default=None, max_length=200),
    project_id: str | None = None,
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    priority: TaskPriority | None = None,
    assigned_user_id: str | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    skip: int = Query(default=0, ge=0),
    user: dict[str, Any] = Depends(get_current_user),
    database: Any = Depends(get_database),
):
    query: dict[str, Any] = {"$and": [visible_task_filter(database, user)]}
    if search:
        pattern = re.escape(search.strip())
        query["$and"].append(
            {
                "$or": [
                    {"title": {"$regex": pattern, "$options": "i"}},
                    {"description": {"$regex": pattern, "$options": "i"}},
                ]
            }
        )
    if project_id:
        query["$and"].append({"project_id": object_id(project_id, "project ID")})
    if status_filter:
        query["$and"].append({"status": status_filter.value})
    if priority:
        query["$and"].append({"priority": priority.value})
    if assigned_user_id:
        query["$and"].append(
            {"assigned_user_id": object_id(assigned_user_id, "assigned user ID")}
        )

    tasks = database.tasks.find(query).sort("created_at", DESCENDING).skip(skip).limit(limit)
    items = list(tasks)
    project_ids = {task["project_id"] for task in items}
    project_names = {
        project["_id"]: project["name"]
        for project in database.projects.find(
            {"_id": {"$in": list(project_ids)}},
            {"name": 1},
        )
    }
    return [
        serialize_task(task, project_names.get(task["project_id"]))
        for task in items
    ]


@router.get("/{task_id}", response_model=TaskRead)
def get_task(
    task_id: str,
    user: dict[str, Any] = Depends(get_current_user),
    database: Any = Depends(get_database),
):
    task = database.tasks.find_one({"_id": object_id(task_id, "task ID")})
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    task_access(database, task, user)
    return load_task_with_project(database, task)


@router.patch("/{task_id}", response_model=TaskRead)
def update_task(
    task_id: str,
    changes: TaskUpdate,
    user: dict[str, Any] = Depends(get_current_user),
    database: Any = Depends(get_database),
):
    task = database.tasks.find_one({"_id": object_id(task_id, "task ID")})
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    project, is_owner = task_access(database, task, user)
    updates = changes.model_dump(exclude_unset=True, mode="json")

    if not is_owner and (set(updates) != {"status"} or updates["status"] is None):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Assigned users may update task status only.",
        )
    if "project_id" in updates:
        new_project_id = object_id(updates["project_id"], "project ID")
        project = database.projects.find_one(
            {"_id": new_project_id, "owner_id": user["_id"]}
        )
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found.")
        updates["project_id"] = new_project_id
    if "assigned_user_id" in updates and updates["assigned_user_id"] is not None:
        assigned_id = object_id(updates["assigned_user_id"], "assigned user ID")
        if database.users.find_one({"_id": assigned_id}, {"_id": 1}) is None:
            raise HTTPException(status_code=422, detail="Assigned user does not exist.")
        updates["assigned_user_id"] = assigned_id
    if "due_date" in updates or "project_id" in updates:
        due_date_value = updates.get("due_date", task.get("due_date"))
        due_date = date.fromisoformat(due_date_value) if due_date_value else None
        validate_due_date(due_date, project)

    if updates:
        database.tasks.update_one({"_id": task["_id"]}, {"$set": updates})
        task.update(updates)
    return load_task_with_project(database, task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: str,
    user: dict[str, Any] = Depends(get_current_user),
    database: Any = Depends(get_database),
):
    task = database.tasks.find_one({"_id": object_id(task_id, "task ID")})
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    _, is_owner = task_access(database, task, user)
    if not is_owner:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the project owner may delete tasks.",
        )
    database.tasks.delete_one({"_id": task["_id"]})
