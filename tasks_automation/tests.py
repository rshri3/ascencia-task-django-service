from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from tasks_automation.models import (
    LaravelUser,
    Project,
    ProjectStatus,
    Task,
    TaskPriority,
    TaskStatus,
    TaskStatusHistory,
    UserRole,
)
from tasks_automation.services import process_overdue_tasks


class OverdueTaskAutomationTests(TestCase):
    def setUp(self):
        now = timezone.now()
        self.admin = LaravelUser.objects.create(
            name='System Admin',
            email='admin@test.local',
            password='hashed-password',
            role=UserRole.ADMIN,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        self.assignee = LaravelUser.objects.create(
            name='John Smith',
            email='john@test.local',
            password='hashed-password',
            role=UserRole.USER,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        self.project = Project.objects.create(
            name='Ascencia Automation Suite',
            description='Test project',
            start_date=now.date(),
            end_date=(now + timedelta(days=15)).date(),
            status=ProjectStatus.ACTIVE,
            created_by=self.admin,
            created_at=now,
            updated_at=now,
        )

    def _create_task(self, title: str, status: str, due_delta: timedelta) -> Task:
        now = timezone.now()
        return Task.objects.create(
            project=self.project,
            assigned_to=self.assignee,
            title=title,
            description='Automated test task',
            status=status,
            priority=TaskPriority.HIGH,
            due_date=now + due_delta,
            created_at=now,
            updated_at=now,
        )

    def test_django_marks_past_due_pending_and_in_progress_tasks_as_overdue(self):
        pending_overdue = self._create_task(
            'Past Due Pending',
            TaskStatus.PENDING,
            timedelta(hours=-3),
        )
        in_progress_overdue = self._create_task(
            'Past Due In Progress',
            TaskStatus.IN_PROGRESS,
            timedelta(days=-2),
        )
        future_pending = self._create_task(
            'Future Pending',
            TaskStatus.PENDING,
            timedelta(days=2),
        )

        call_command('mark_overdue_tasks')

        pending_overdue.refresh_from_db()
        in_progress_overdue.refresh_from_db()
        future_pending.refresh_from_db()

        self.assertEqual(pending_overdue.status, TaskStatus.OVERDUE)
        self.assertEqual(in_progress_overdue.status, TaskStatus.OVERDUE)
        self.assertEqual(future_pending.status, TaskStatus.PENDING)

        self.assertEqual(
            TaskStatusHistory.objects.filter(
                task=pending_overdue,
                old_status=TaskStatus.PENDING,
                new_status=TaskStatus.OVERDUE,
                changed_by__isnull=True,
            ).count(),
            1,
        )
        self.assertEqual(
            TaskStatusHistory.objects.filter(
                task=in_progress_overdue,
                old_status=TaskStatus.IN_PROGRESS,
                new_status=TaskStatus.OVERDUE,
                changed_by__isnull=True,
            ).count(),
            1,
        )
        self.assertEqual(TaskStatusHistory.objects.filter(task=future_pending).count(), 0)

    def test_django_does_not_modify_done_tasks(self):
        done_task = self._create_task(
            'Completed Past Due Task',
            TaskStatus.DONE,
            timedelta(days=-5),
        )

        result = process_overdue_tasks()

        done_task.refresh_from_db()
        self.assertEqual(result.updated_count, 0)
        self.assertEqual(done_task.status, TaskStatus.DONE)
        self.assertEqual(TaskStatusHistory.objects.filter(task=done_task).count(), 0)

    def test_django_does_not_modify_closed_tasks(self):
        closed_task = self._create_task(
            'Closed Past Due Task',
            TaskStatus.CLOSED,
            timedelta(days=-10),
        )

        result = process_overdue_tasks()

        closed_task.refresh_from_db()
        self.assertEqual(result.updated_count, 0)
        self.assertEqual(closed_task.status, TaskStatus.CLOSED)
        self.assertEqual(TaskStatusHistory.objects.filter(task=closed_task).count(), 0)

    def test_dry_run_detects_without_mutating_database(self):
        pending_overdue = self._create_task(
            'Dry Run Task',
            TaskStatus.PENDING,
            timedelta(hours=-1),
        )

        call_command('mark_overdue_tasks', '--dry-run')

        pending_overdue.refresh_from_db()
        self.assertEqual(pending_overdue.status, TaskStatus.PENDING)
        self.assertEqual(TaskStatusHistory.objects.filter(task=pending_overdue).count(), 0)
