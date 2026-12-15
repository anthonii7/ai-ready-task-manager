from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.exceptions import NotFoundError
from app.models import Task, User
from app.schemas.task import (
    MessageResponse,
    SuggestionResponse,
    TaskCreate,
    TaskResponse,
    TaskUpdate,
)

router = APIRouter(prefix="/tasks", tags=["Tasks"])

NOT_FOUND = {404: {"description": "Task not found (or it belongs to someone else)"}}
NOT_LOGGED_IN = {401: {"description": "Not logged in or token expired"}}


def get_owned_task(db: Session, task_id: int, user: User) -> Task:
    """
    Find a task that belongs to this user.
    Missing tasks and other people's tasks both give 404,
    so nobody can find out which task ids exist.
    """
    task = db.query(Task).filter(Task.id == task_id, Task.owner_id == user.id).first()
    if task is None:
        raise NotFoundError(f"Task {task_id} not found")
    return task


def notify_task_created(task_id: int, title: str) -> None:
    """background task - runs after the response is sent"""
    print(f"Task {task_id} created: {title}")


@router.post(
    "/",
    response_model=TaskResponse,
    status_code=201,
    summary="Create a task",
    responses={**NOT_LOGGED_IN},
)
def create_task(
    task: TaskCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create a task for the logged-in user.

    - **title**: required, 1-200 characters
    - **description**: optional, up to 500 characters
    - **completed**: optional, defaults to `false`
    - A "task created" notification runs in the background afterwards
    """
    db_task = Task(**task.model_dump(), owner_id=current_user.id)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    # only scheduled after the commit worked - pass simple values, not the db session
    background_tasks.add_task(notify_task_created, db_task.id, db_task.title)
    return db_task


@router.get("/", response_model=list[TaskResponse], summary="List my tasks", responses={**NOT_LOGGED_IN})
def list_tasks(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    List the logged-in user's tasks.

    - Only your own tasks, never anyone else's
    """
    return db.query(Task).filter(Task.owner_id == current_user.id).all()


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Get one task",
    responses={**NOT_FOUND, **NOT_LOGGED_IN},
)
def get_task(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Get one of your tasks by id.

    - **404** if it doesn't exist or isn't yours
    """
    return get_owned_task(db, task_id, current_user)


@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Update part of a task",
    responses={**NOT_FOUND, **NOT_LOGGED_IN},
)
def update_task(
    task_id: int,
    updates: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Change only the fields you send.

    - Example: `{"completed": true}` just marks it done
    - **description** can be set to `null`; **title** and **completed** can't
    - **404** if it doesn't exist or isn't yours
    """
    task = get_owned_task(db, task_id, current_user)
    for field, value in updates.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete(
    "/{task_id}",
    response_model=MessageResponse,
    summary="Delete a task",
    responses={**NOT_FOUND, **NOT_LOGGED_IN},
)
def delete_task(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Delete one of your tasks.

    - Returns `{"message": "Task <id> deleted"}`
    - **404** if it doesn't exist or isn't yours
    """
    task = get_owned_task(db, task_id, current_user)
    db.delete(task)
    db.commit()
    return {"message": f"Task {task_id} deleted"}


@router.get(
    "/{task_id}/suggest",
    response_model=SuggestionResponse,
    summary="Get an AI suggestion (placeholder)",
    responses={**NOT_FOUND, **NOT_LOGGED_IN},
)
def suggest(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    "AI-ready" endpoint - a fixed placeholder for now.

    - Reads your task from the database
    - Returns a mock suggestion with `source: "mock-ai"`
    - Later modules (embeddings / RAG) would plug a real model in right here
    """
    task = get_owned_task(db, task_id, current_user)
    return {
        "task_id": task.id,
        "task_title": task.title,
        "suggestion": "Break this task into smaller steps and start with the first one today.",
        "source": "mock-ai",
        "note": "Placeholder response. A real AI model will plug in here in a later module.",
    }
