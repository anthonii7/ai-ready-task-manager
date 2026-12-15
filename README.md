# AI-Ready Task Manager API

Module 5 project: a FastAPI task manager with JWT login, SQLite storage through SQLAlchemy, per-user tasks, custom errors, a background notification, tests, and a placeholder "AI" endpoint.

## Setup

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp env.example .env
```

Open `.env` and replace `SECRET_KEY` with your own random string:

```
python3 -c "import secrets; print(secrets.token_hex(32))"
```

The app refuses to start without a `SECRET_KEY`, so the secret never lives in the code.

## Run it

```
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs

1. `POST /auth/register` with a username, email, and password
2. Click **Authorize** and log in with that username and password
3. Create tasks, list them, and try `GET /tasks/{id}/suggest`

## Run the tests

```
python -m pytest tests/ -v
```

The tests use an in-memory SQLite database, so they never touch `tasks.db`.

## Endpoints

| Method | Path | Auth | Does |
|---|---|---|---|
| GET | `/health` | No | `{"status": "ok"}` |
| POST | `/auth/register` | No | Create a user (201). Never returns the password or hash |
| POST | `/auth/token` | No | Log in with **form fields**, get a bearer token |
| GET | `/auth/me` | Yes | Your profile |
| POST | `/tasks/` | Yes | Create a task (201) |
| GET | `/tasks/` | Yes | Your tasks only |
| GET | `/tasks/{id}` | Yes | One of your tasks |
| PATCH | `/tasks/{id}` | Yes | Change only the fields you send |
| DELETE | `/tasks/{id}` | Yes | `{"message": "Task <id> deleted"}` |
| GET | `/tasks/{id}/suggest` | Yes | Mock AI suggestion (`source: "mock-ai"`) |

## Errors

| Code | When | Body |
|---|---|---|
| 401 | No token, bad token, expired token, wrong password | FastAPI's `{"detail": ...}` |
| 404 | Task doesn't exist **or isn't yours** | `{"error": "NotFoundError", "message": ..., "status_code": 404}` |
| 409 | Username or email already taken | `{"error": "DuplicateError", "message": ..., "status_code": 409}` |
| 422 | Validation failed | FastAPI's standard `detail` list |

## Project structure

```
task-manager/
├── app/
│   ├── main.py          ← app, metadata, CORS, error handler, routers
│   ├── config.py        ← loads .env (SECRET_KEY, token minutes, DATABASE_URL)
│   ├── database.py      ← engine, SessionLocal, Base, get_db()
│   ├── auth.py          ← bcrypt hashing, JWT create/check, get_current_user
│   ├── exceptions.py    ← NotFoundError, DuplicateError + one JSON handler
│   ├── models/          ← User, Task (User.tasks <-> Task.owner)
│   ├── schemas/         ← Create / Update / Response schemas
│   └── routers/         ← auth.py, tasks.py
├── tests/               ← conftest.py (in-memory db) + 15 tests
├── env.example          ← copy to .env
├── requirements.txt
└── pytest.ini
```

## Design decisions

- **404 for other people's tasks, not 403.** If Bob asks for Alice's task 5, he gets the same 404 as a task that doesn't exist. A 403 would tell him that task 5 is real. Every task route goes through one helper, `get_owned_task()`, which filters by both the id and the owner.
- **One error handler for both custom errors.** `NotFoundError` and `DuplicateError` both inherit from `AppError`, which holds the status code, so a single handler gives every domain error the same JSON shape.
- **PATCH can clear `description` but not `title` or `completed`.** A validator rejects `null` only for fields that were actually sent, so leaving a field out still means "don't change it."
- **The notification is scheduled after the commit.** If saving the task fails, no notification goes out. It gets the task's id and title, not the database session.

## Notes

- `bcrypt` is pinned to 4.0.1 because newer versions don't work with passlib.
- Passwords over 72 bytes are rejected with 422 instead of being silently cut off (bcrypt's limit).
- CORS only allows `http://localhost:8501`, the Streamlit frontend for Module 6.
