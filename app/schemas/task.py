from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200, examples=["Finish the FastAPI project"])
    description: Optional[str] = Field(default=None, max_length=500, examples=["Auth, CRUD, tests, docs"])
    completed: bool = False


class TaskUpdate(BaseModel):
    """PATCH - every field optional, only the ones sent get changed"""
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=500)
    completed: Optional[bool] = None

    @field_validator("title", "completed")
    @classmethod
    def not_null(cls, v):
        # this only runs for fields the client actually sent,
        # so leaving title out is fine but sending "title": null is not
        if v is None:
            raise ValueError("can't be null")
        return v


class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    completed: bool
    owner_id: int

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "title": "Finish the FastAPI project",
                "description": "Auth, CRUD, tests, docs",
                "completed": False,
                "owner_id": 1,
            }
        },
    )


class SuggestionResponse(BaseModel):
    task_id: int
    task_title: str
    suggestion: str
    source: str
    note: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "task_id": 1,
                "task_title": "Finish the FastAPI project",
                "suggestion": "Break this task into smaller steps and start with the first one today.",
                "source": "mock-ai",
                "note": "Placeholder response. A real AI model will plug in here in a later module.",
            }
        },
    )


class MessageResponse(BaseModel):
    message: str

    model_config = ConfigDict(json_schema_extra={"example": {"message": "Task 1 deleted"}})
