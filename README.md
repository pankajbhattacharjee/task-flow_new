# TaskFlow

TaskFlow is a student project and task management app. It has a React/Vite frontend and a FastAPI backend backed by MongoDB, with JWT authentication, project/task permissions, dashboard metrics, search, and filtering.

## Technology

- Frontend: React, Vite, React Router, CSS
- Backend: Python, FastAPI, Pydantic, PyMongo
- Database: MongoDB
- Authentication: JWT in an HTTP-only cookie, bcrypt password hashing
- Tests: pytest, FastAPI TestClient, mongomock

## Project structure

```
taskflow/
├── backend/
│   ├── app/
│   │   ├── models/
│   │   ├── routes/
│   │   ├── schemas/
│   │   ├── utils/
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   ├── tests/
│   ├── .env.example
│   ├── main.py
│   ├── migrate_sqlite.py
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── components/
│       ├── context/
│       ├── pages/
│       ├── services/
│       ├── App.jsx
│       └── main.jsx
├── index.html
├── package.json
└── vite.config.js
```

## Setup

Requirements: Python 3.10+, Node.js, npm, and a running MongoDB instance.

From the project root, copy `backend\.env.example` to `backend\.env`. Set `MONGODB_URL`, `MONGODB_DATABASE`, and `FRONTEND_URL` for your environment. Generate a strong JWT secret:

```powershell
Copy-Item backend\.env.example backend\.env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Put the generated value in `JWT_SECRET` in `backend\.env`. Do not commit the `.env` file.

## Start the backend

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8001
```

The API runs at `http://127.0.0.1:8001`; interactive API documentation is at `http://127.0.0.1:8001/docs`. Configure `JWT_SECRET` before starting the API.

## Start the frontend

From the project root, in a second terminal:

```powershell
npm install
npm run dev
```

The frontend runs at `http://127.0.0.1:5173`. Vite proxies `/api/` requests to the backend on port `8001`.

## Migrate existing SQLite data

The migration reads the existing SQLite database in read-only mode and leaves it unchanged. It creates one “Imported Tasks” project for each existing account and can be safely rerun without duplicating imported records.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe migrate_sqlite.py --sqlite-path taskflow.db
```

Existing Scrypt password hashes are retained. The API upgrades each account to bcrypt after that user successfully signs in. Tasks that have no account to associate with cause migration to stop with an error rather than being silently discarded.

## API overview

All application endpoints are under `/api`. Authenticated requests use the HTTP-only session cookie; bearer JWTs are also accepted.

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/register` | Register and sign in |
| POST | `/api/auth/login` | Sign in with username or email |
| POST | `/api/auth/logout` | Clear the session cookie |
| GET | `/api/auth/me` | Get the signed-in user |
| GET | `/api/users` | List registered users without password data |
| GET, POST | `/api/projects` | List owned projects or create a project |
| GET, PATCH, DELETE | `/api/projects/{id}` | View, edit, or delete an owned project |
| GET, POST | `/api/tasks` | Search/filter visible tasks or create a task |
| GET, PATCH, DELETE | `/api/tasks/{id}` | View, update, or delete a task |
| GET | `/api/dashboard` | Dashboard metrics and recent tasks |

Task query filters include `search`, `project_id`, `status`, `priority`, and `assigned_user_id`. Project owners can manage all project tasks; assignees can update only task status.

## Tests

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pytest -q
```
