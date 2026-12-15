from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401  - registers the User and Task tables with Base
from app.database import Base, engine
from app.exceptions import AppError, app_error_handler
from app.routers import auth, tasks

Base.metadata.create_all(bind=engine)

tags_metadata = [
    {"name": "Health", "description": "Check that the API is running."},
    {"name": "Authentication", "description": "Register, log in for a token, and view your profile."},
    {"name": "Tasks", "description": "Your tasks - every endpoint needs a token and only shows your own tasks."},
]

# kept flush left so it renders as Markdown in /docs
description = """
A task manager API with JWT login, SQLite storage, and a placeholder "AI" endpoint.

## Quick start
1. Register at `POST /auth/register`
2. Click **Authorize** and log in with the same username and password
3. Create tasks at `POST /tasks/`
4. Try `GET /tasks/{id}/suggest` for the mock AI suggestion

## Errors
* `401` - not logged in, wrong password, or expired token
* `404` - task doesn't exist or isn't yours
* `409` - username or email already taken
* `422` - the data didn't pass validation
"""

app = FastAPI(
    title="AI-Ready Task Manager API",
    description=description,
    version="1.0.0",
    openapi_tags=tags_metadata,
)

# only the local Streamlit frontend (Module 6) can call this from a browser
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

# NotFoundError and DuplicateError both inherit from AppError, so one handler covers both
app.add_exception_handler(AppError, app_error_handler)

app.include_router(auth.router)
app.include_router(tasks.router)


@app.get("/health", tags=["Health"], summary="Health check")
def health():
    """
    Quick check that the server is up.

    - Returns `{"status": "ok"}`
    """
    return {"status": "ok"}
