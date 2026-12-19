from typing import Any

from fastapi import APIRouter, Depends

from app.database import get_database
from app.dependencies import get_current_user
from app.routes.tasks import serialize_task, visible_task_filter
from app.schemas.task import TaskStatus

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("")
def get_dashboard(
    user: dict[str, Any] = Depends(get_current_user),
    database: Any = Depends(get_database),
):
    project_ids = [
        project["_id"]
        for project in database.projects.find({"owner_id": user["_id"]}, {"_id": 1})
    ]
    owned_tasks = {"project_id": {"$in": project_ids}}
    visible_tasks = visible_task_filter(database, user)
    recent_documents = list(
        database.tasks.find(visible_tasks).sort("created_at", -1).limit(10)
    )
    project_names = {
        project["_id"]: project["name"]
        for project in database.projects.find(
            {"_id": {"$in": [task["project_id"] for task in recent_documents]}},
            {"name": 1},
        )
    }
    return {
        "total_projects": len(project_ids),
        "total_tasks_under_owned_projects": database.tasks.count_documents(owned_tasks),
        "total_tasks_assigned": database.tasks.count_documents(
            {"assigned_user_id": user["_id"]}
        ),
        "to_do": database.tasks.count_documents(
            {"$and": [visible_tasks, {"status": TaskStatus.TODO.value}]}
        ),
        "in_progress": database.tasks.count_documents(
            {"$and": [visible_tasks, {"status": TaskStatus.IN_PROGRESS.value}]}
        ),
        "completed": database.tasks.count_documents(
            {"$and": [visible_tasks, {"status": TaskStatus.COMPLETED.value}]}
        ),
        "blocked": database.tasks.count_documents(
            {"$and": [visible_tasks, {"status": TaskStatus.BLOCKED.value}]}
        ),
        "recent_tasks": [
            {
                **serialize_task(task, project_names.get(task["project_id"])),
            }
            for task in recent_documents
        ],
    }
