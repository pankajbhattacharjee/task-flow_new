from datetime import date, datetime, timezone
from typing import Any

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.database import get_database
from app.dependencies import get_current_user
from app.schemas.project import ProjectCreate, ProjectRead, ProjectStatus, ProjectUpdate
from app.utils.ids import object_id

router = APIRouter(prefix="/api/projects", tags=["projects"])


def serialize_project(project: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(project["_id"]),
        "name": project["name"],
        "description": project.get("description", ""),
        "owner_id": str(project["owner_id"]),
        "start_date": project.get("start_date"),
        "end_date": project.get("end_date"),
        "status": project["status"],
        "created_at": project["created_at"],
    }


def ensure_valid_dates(start_date: date | None, end_date: date | None) -> None:
    if start_date and end_date and end_date < start_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="End date cannot be before start date.",
        )


def owned_project(database: Any, project_id: str, user: dict[str, Any]):
    project = database.projects.find_one(
        {"_id": object_id(project_id, "project ID"), "owner_id": user["_id"]}
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(
    project: ProjectCreate,
    user: dict[str, Any] = Depends(get_current_user),
    database: Any = Depends(get_database),
):
    document = project.model_dump(mode="json")
    document["owner_id"] = user["_id"]
    document["created_at"] = datetime.now(timezone.utc).isoformat()
    result = database.projects.insert_one(document)
    document["_id"] = result.inserted_id
    return serialize_project(document)


@router.get("", response_model=list[ProjectRead])
def list_projects(
    user: dict[str, Any] = Depends(get_current_user),
    database: Any = Depends(get_database),
):
    projects = database.projects.find({"owner_id": user["_id"]}).sort("created_at", -1)
    return [serialize_project(project) for project in projects]


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(
    project_id: str,
    user: dict[str, Any] = Depends(get_current_user),
    database: Any = Depends(get_database),
):
    return serialize_project(owned_project(database, project_id, user))


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(
    project_id: str,
    changes: ProjectUpdate,
    user: dict[str, Any] = Depends(get_current_user),
    database: Any = Depends(get_database),
):
    project = owned_project(database, project_id, user)
    updates = changes.model_dump(exclude_unset=True, mode="json")
    merged_start = updates.get("start_date", project.get("start_date"))
    merged_end = updates.get("end_date", project.get("end_date"))
    ensure_valid_dates(
        date.fromisoformat(merged_start) if isinstance(merged_start, str) else merged_start,
        date.fromisoformat(merged_end) if isinstance(merged_end, str) else merged_end,
    )
    if updates:
        database.projects.update_one({"_id": project["_id"]}, {"$set": updates})
        project.update(updates)
    return serialize_project(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: str,
    user: dict[str, Any] = Depends(get_current_user),
    database: Any = Depends(get_database),
):
    project = owned_project(database, project_id, user)
    database.tasks.delete_many({"project_id": project["_id"]})
    database.projects.delete_one({"_id": project["_id"]})
