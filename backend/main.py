"""TaskFlow API: a small FastAPI service backed by SQLite."""
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from typing import Literal, Optional

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

DB_PATH = os.getenv("TASKFLOW_DB", "taskflow.db")
SESSION_COOKIE = "taskflow_session"
SESSION_LIFETIME = 60 * 60 * 24 * 14
COOKIE_SECURE = os.getenv("TASKFLOW_COOKIE_SECURE", "").lower() in {"1", "true", "yes"}
SCRYPT_N = 2**14

Status = Literal["todo", "doing", "done"]
Priority = Literal["low", "medium", "high"]


class AuthCredentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class User(BaseModel):
    id: int
    email: str


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    notes: str = ""
    priority: Priority = "medium"
    status: Status = "todo"


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    notes: Optional[str] = None
    priority: Optional[Priority] = None
    status: Optional[Status] = None


class Task(TaskCreate):
    id: int
    created_at: str


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with db() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                priority TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'todo',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE
            )"""
        )
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(tasks)")}
        if "user_id" not in columns:
            conn.execute(
                "ALTER TABLE tasks ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE CASCADE"
            )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_user_id ON tasks(user_id)")
        conn.execute(
            """CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at INTEGER NOT NULL
            )"""
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_expires_at ON sessions(expires_at)")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=8,
        p=1,
        dklen=64,
    )
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, digest_hex = stored_hash.split("$")
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    if len(salt) != 16 or len(expected) != 64:
        return False
    actual = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=8,
        p=1,
        dklen=len(expected),
    )
    return hmac.compare_digest(actual, expected)


DUMMY_PASSWORD_HASH = hash_password("not-a-real-user-password")


def normalize_email(email: str) -> str:
    normalized = email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
        raise HTTPException(status_code=422, detail="Enter a valid email address.")
    return normalized


def issue_session(conn: sqlite3.Connection, user_id: int) -> str:
    now = int(time.time())
    conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("ascii")).hexdigest()
    conn.execute(
        "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
        (token_hash, user_id, now + SESSION_LIFETIME),
    )
    return token


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_LIFETIME,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


def current_user(request: Request) -> User:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="Please sign in.")

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = int(time.time())
    with db() as conn:
        row = conn.execute(
            """SELECT users.id, users.email, sessions.expires_at
               FROM sessions JOIN users ON users.id = sessions.user_id
               WHERE sessions.token_hash = ?""",
            (token_hash,),
        ).fetchone()
        if row is not None and row["expires_at"] <= now:
            conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))
            row = None
    if row is None:
        raise HTTPException(status_code=401, detail="Please sign in.")
    return User(id=row["id"], email=row["email"])


app = FastAPI(title="TaskFlow API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/auth/register", response_model=User, status_code=201)
def register(credentials: AuthCredentials, response: Response):
    email = normalize_email(credentials.email)
    password_hash = hash_password(credentials.password)
    with db() as conn:
        existing_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        try:
            cursor = conn.execute(
                "INSERT INTO users (email, password_hash) VALUES (?, ?)",
                (email, password_hash),
            )
        except sqlite3.IntegrityError as exc:
            if "users.email" not in str(exc):
                raise
            raise HTTPException(status_code=409, detail="An account with this email already exists.") from exc
        user_id = cursor.lastrowid
        if user_id is None:
            raise RuntimeError("Account creation did not return an ID.")
        if existing_users == 0:
            conn.execute("UPDATE tasks SET user_id = ? WHERE user_id IS NULL", (user_id,))
        token = issue_session(conn, user_id)
    set_session_cookie(response, token)
    return User(id=user_id, email=email)


@app.post("/api/auth/login", response_model=User)
def login(credentials: AuthCredentials, response: Response):
    email = normalize_email(credentials.email)
    with db() as conn:
        row = conn.execute(
            "SELECT id, email, password_hash FROM users WHERE email = ?",
            (email,),
        ).fetchone()
        password_hash = row["password_hash"] if row is not None else DUMMY_PASSWORD_HASH
        valid_password = verify_password(credentials.password, password_hash)
        if row is None or not valid_password:
            raise HTTPException(status_code=401, detail="Invalid email or password.")
        user_id = row["id"]
        token = issue_session(conn, user_id)
    set_session_cookie(response, token)
    return User(id=user_id, email=email)


@app.post("/api/auth/logout", status_code=204)
def logout(request: Request, response: Response):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        with db() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))
    response.delete_cookie(
        SESSION_COOKIE,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


@app.get("/api/auth/me", response_model=User)
def get_me(user: User = Depends(current_user)):
    return user


@app.get("/api/tasks", response_model=list[Task])
def list_tasks(status: Optional[Status] = None, user: User = Depends(current_user)):
    query, args = "SELECT * FROM tasks WHERE user_id = ?", [user.id]
    if status:
        query += " AND status = ?"
        args.append(status)
    with db() as conn:
        rows = conn.execute(query + " ORDER BY id DESC", args).fetchall()
    return [dict(r) for r in rows]


@app.post("/api/tasks", response_model=Task, status_code=201)
def create_task(task: TaskCreate, user: User = Depends(current_user)):
    with db() as conn:
        cur = conn.execute(
            "INSERT INTO tasks (title, notes, priority, status, user_id) VALUES (?, ?, ?, ?, ?)",
            (task.title.strip(), task.notes, task.priority, task.status, user.id),
        )
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


@app.patch("/api/tasks/{task_id}", response_model=Task)
def update_task(task_id: int, changes: TaskUpdate, user: User = Depends(current_user)):
    fields = changes.model_dump(exclude_none=True)
    with db() as conn:
        if fields:
            sets = ", ".join(f"{k} = ?" for k in fields)
            conn.execute(
                f"UPDATE tasks SET {sets} WHERE id = ? AND user_id = ?",
                (*fields.values(), task_id, user.id),
            )
        row = conn.execute(
            "SELECT * FROM tasks WHERE id = ? AND user_id = ?",
            (task_id, user.id),
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Task not found")
    return dict(row)


@app.delete("/api/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, user: User = Depends(current_user)):
    with db() as conn:
        cur = conn.execute(
            "DELETE FROM tasks WHERE id = ? AND user_id = ?",
            (task_id, user.id),
        )
    if cur.rowcount == 0:
        raise HTTPException(404, "Task not found")
