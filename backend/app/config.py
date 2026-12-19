import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://127.0.0.1:27017")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "taskflow")
JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_EXPIRES_MINUTES = int(os.getenv("JWT_EXPIRES_MINUTES", "60"))
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://127.0.0.1:5173")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "").lower() in {"1", "true", "yes"}
TASKFLOW_DB = os.getenv(
    "TASKFLOW_DB",
    str(Path(__file__).resolve().parents[1] / "taskflow.db"),
)
SESSION_COOKIE = "taskflow_session"

if len(JWT_SECRET) < 32:
    raise RuntimeError(
        "Set JWT_SECRET in backend/.env to a random value of at least 32 characters."
    )
if JWT_EXPIRES_MINUTES < 1:
    raise RuntimeError("JWT_EXPIRES_MINUTES must be a positive integer.")
