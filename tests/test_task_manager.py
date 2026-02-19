"""Tests for task_manager module.

Coverage gaps (intentional):
- cancel_task: not tested at all
- get_overdue_tasks: not tested
- get_summary: not tested
- filter_by_tag / filter_by_assignee: not tested
- update_task with invalid field: not tested
- complete_task from CANCELLED status: not tested
- start_task from non-TODO status: not tested
"""

import pytest

from src.task_manager import Priority, Status, TaskError, TaskManager


class TestTaskCreation:
    def setup_method(self):
        self.tm = TaskManager()

    def test_create_basic_task(self):
        task = self.tm.create_task("Write tests")
        assert task.id == 1
        assert task.title == "Write tests"
        assert task.status == Status.TODO
        assert task.priority == Priority.MEDIUM

    def test_create_task_with_options(self):
        task = self.tm.create_task(
            "Deploy app",
            description="Push to production",
            priority=Priority.HIGH,
            assignee="alice",
            tags=["devops", "release"],
        )
        assert task.priority == Priority.HIGH
        assert task.assignee == "alice"
        assert "devops" in task.tags

    def test_create_task_empty_title_raises(self):
        with pytest.raises(TaskError, match="cannot be empty"):
            self.tm.create_task("   ")

    def test_ids_are_sequential(self):
        t1 = self.tm.create_task("First")
        t2 = self.tm.create_task("Second")
        assert t2.id == t1.id + 1

    # MISSING: title whitespace stripping is tested implicitly but never
    # asserted directly (title.strip() behaviour).


class TestTaskRetrieval:
    def setup_method(self):
        self.tm = TaskManager()
        self.task = self.tm.create_task("Sample task")

    def test_get_existing_task(self):
        fetched = self.tm.get_task(self.task.id)
        assert fetched.title == "Sample task"

    def test_get_nonexistent_task_raises(self):
        with pytest.raises(TaskError, match="not found"):
            self.tm.get_task(999)


class TestTaskUpdate:
    def setup_method(self):
        self.tm = TaskManager()
        self.task = self.tm.create_task("Original title")

    def test_update_title(self):
        updated = self.tm.update_task(self.task.id, title="New title")
        assert updated.title == "New title"

    def test_update_priority(self):
        updated = self.tm.update_task(self.task.id, priority=Priority.CRITICAL)
        assert updated.priority == Priority.CRITICAL

    # MISSING: update with empty title should raise TaskError
    # MISSING: update with unknown field should raise TaskError
    # MISSING: update_at timestamp actually changes


class TestTaskDeletion:
    def setup_method(self):
        self.tm = TaskManager()
        self.task = self.tm.create_task("To be deleted")

    def test_delete_task(self):
        self.tm.delete_task(self.task.id)
        with pytest.raises(TaskError):
            self.tm.get_task(self.task.id)

    def test_delete_nonexistent_raises(self):
        with pytest.raises(TaskError, match="not found"):
            self.tm.delete_task(999)


class TestStatusTransitions:
    def setup_method(self):
        self.tm = TaskManager()
        self.task = self.tm.create_task("Workflow task")

    def test_start_task(self):
        started = self.tm.start_task(self.task.id)
        assert started.status == Status.IN_PROGRESS

    def test_complete_task_from_in_progress(self):
        self.tm.start_task(self.task.id)
        completed = self.tm.complete_task(self.task.id)
        assert completed.status == Status.DONE

    def test_complete_task_directly_from_todo(self):
        completed = self.tm.complete_task(self.task.id)
        assert completed.status == Status.DONE

    def test_start_already_in_progress_raises(self):
        self.tm.start_task(self.task.id)
        with pytest.raises(TaskError, match="Cannot start"):
            self.tm.start_task(self.task.id)

    # MISSING: cancel_task happy path
    # MISSING: cancel_task on a DONE task should raise
    # MISSING: complete_task on a CANCELLED task should raise
    # MISSING: start_task on a DONE task should raise


class TestFilters:
    def setup_method(self):
        self.tm = TaskManager()
        self.tm.create_task("Task A", priority=Priority.HIGH, assignee="alice", tags=["backend"])
        self.tm.create_task("Task B", priority=Priority.LOW, assignee="bob", tags=["frontend"])
        self.tm.create_task("Task C", priority=Priority.HIGH, assignee="alice", tags=["backend"])

    def test_filter_by_priority(self):
        high = self.tm.filter_by_priority(Priority.HIGH)
        assert len(high) == 2

    def test_filter_by_status(self):
        todos = self.tm.filter_by_status(Status.TODO)
        assert len(todos) == 3

    def test_list_tasks(self):
        assert len(self.tm.list_tasks()) == 3

    # MISSING: filter_by_assignee
    # MISSING: filter_by_tag
    # MISSING: get_overdue_tasks (requires mocking time)
    # MISSING: get_summary
