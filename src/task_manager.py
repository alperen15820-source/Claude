"""Task management module."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import time


class Priority(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class Status(Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"


@dataclass
class Task:
    id: int
    title: str
    description: str = ""
    priority: Priority = Priority.MEDIUM
    status: Status = Status.TODO
    assignee: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    due_date: Optional[float] = None


class TaskError(Exception):
    pass


class TaskManager:
    """Manages a collection of tasks."""

    def __init__(self) -> None:
        self._tasks: dict[int, Task] = {}
        self._next_id: int = 1

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def create_task(
        self,
        title: str,
        description: str = "",
        priority: Priority = Priority.MEDIUM,
        assignee: Optional[str] = None,
        tags: Optional[list[str]] = None,
        due_date: Optional[float] = None,
    ) -> Task:
        if not title.strip():
            raise TaskError("Task title cannot be empty.")
        task = Task(
            id=self._next_id,
            title=title.strip(),
            description=description,
            priority=priority,
            assignee=assignee,
            tags=tags or [],
            due_date=due_date,
        )
        self._tasks[self._next_id] = task
        self._next_id += 1
        return task

    def get_task(self, task_id: int) -> Task:
        task = self._tasks.get(task_id)
        if task is None:
            raise TaskError(f"Task {task_id} not found.")
        return task

    def update_task(self, task_id: int, **kwargs) -> Task:
        task = self.get_task(task_id)
        allowed = {"title", "description", "priority", "assignee", "tags", "due_date"}
        for key, value in kwargs.items():
            if key not in allowed:
                raise TaskError(f"'{key}' is not an updatable field.")
            if key == "title" and not str(value).strip():
                raise TaskError("Task title cannot be empty.")
            setattr(task, key, value)
        task.updated_at = time.time()
        return task

    def delete_task(self, task_id: int) -> None:
        if task_id not in self._tasks:
            raise TaskError(f"Task {task_id} not found.")
        del self._tasks[task_id]

    # ------------------------------------------------------------------
    # Status transitions
    # ------------------------------------------------------------------

    def start_task(self, task_id: int) -> Task:
        task = self.get_task(task_id)
        if task.status != Status.TODO:
            raise TaskError(
                f"Cannot start task in status '{task.status.value}'."
            )
        task.status = Status.IN_PROGRESS
        task.updated_at = time.time()
        return task

    def complete_task(self, task_id: int) -> Task:
        task = self.get_task(task_id)
        if task.status not in (Status.TODO, Status.IN_PROGRESS):
            raise TaskError(
                f"Cannot complete task in status '{task.status.value}'."
            )
        task.status = Status.DONE
        task.updated_at = time.time()
        return task

    def cancel_task(self, task_id: int) -> Task:
        task = self.get_task(task_id)
        if task.status == Status.DONE:
            raise TaskError("Cannot cancel a completed task.")
        task.status = Status.CANCELLED
        task.updated_at = time.time()
        return task

    # ------------------------------------------------------------------
    # Queries / filters
    # ------------------------------------------------------------------

    def list_tasks(self) -> list[Task]:
        return list(self._tasks.values())

    def filter_by_status(self, status: Status) -> list[Task]:
        return [t for t in self._tasks.values() if t.status == status]

    def filter_by_priority(self, priority: Priority) -> list[Task]:
        return [t for t in self._tasks.values() if t.priority == priority]

    def filter_by_assignee(self, assignee: str) -> list[Task]:
        return [t for t in self._tasks.values() if t.assignee == assignee]

    def filter_by_tag(self, tag: str) -> list[Task]:
        return [t for t in self._tasks.values() if tag in t.tags]

    def get_overdue_tasks(self) -> list[Task]:
        now = time.time()
        return [
            t
            for t in self._tasks.values()
            if t.due_date is not None
            and t.due_date < now
            and t.status not in (Status.DONE, Status.CANCELLED)
        ]

    def get_summary(self) -> dict:
        total = len(self._tasks)
        by_status: dict[str, int] = {}
        by_priority: dict[str, int] = {}
        for task in self._tasks.values():
            by_status[task.status.value] = by_status.get(task.status.value, 0) + 1
            by_priority[task.priority.name] = (
                by_priority.get(task.priority.name, 0) + 1
            )
        return {
            "total": total,
            "by_status": by_status,
            "by_priority": by_priority,
            "overdue": len(self.get_overdue_tasks()),
        }
