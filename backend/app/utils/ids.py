from bson import ObjectId
from fastapi import HTTPException


def object_id(value: str, label: str = "ID") -> ObjectId:
    if not ObjectId.is_valid(value):
        raise HTTPException(status_code=422, detail=f"Invalid {label}.")
    return ObjectId(value)
