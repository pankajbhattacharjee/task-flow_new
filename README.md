# TaskFlow

A task board with a React (Vite) frontend and a FastAPI + SQLite backend.

```
taskflow/
├── backend/    FastAPI app (main.py), SQLite storage
└── frontend/   React + Vite UI
```

## Run it

Backend (http://127.0.0.1:8001, docs at /docs):

```bash
cd backend
python -m venv .venv
pip install -r ../requirements.txt
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8001
```

Frontend (http://127.0.0.1:5173), run from the project root in a second terminal:

```bash
npm install
npm run dev
```

Vite proxies `/api/` to the backend, so no extra config is needed.

Create an account or sign in from the app. Passwords must be at least 8 characters. Tasks are private to each account. Existing tasks in an older database are assigned to the first account registered after upgrading. For HTTPS deployments, set `TASKFLOW_COOKIE_SECURE=true` so session cookies are sent only over HTTPS.

## API

| Method | Path | Purpose |
|--------|------|---------|
| POST | /api/auth/register | Create an account and sign in |
| POST | /api/auth/login | Sign in |
| POST | /api/auth/logout | Sign out |
| GET | /api/auth/me | Get the signed-in account |
| GET | /api/tasks?status=todo | List tasks, optionally by status |
| POST | /api/tasks | Create a task |
| PATCH | /api/tasks/{id} | Update title, notes, priority or status |
| DELETE | /api/tasks/{id} | Delete a task |

Set `TASKFLOW_DB` to change the SQLite file location.
