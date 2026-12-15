# import both models here so SQLAlchemy knows about both tables
# (and the "Task" / "User" names in the relationships can be found)
from app.models.task import Task
from app.models.user import User

__all__ = ["Task", "User"]
