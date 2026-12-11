import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from django.db import transaction
from django.utils import timezone

from tasks_automation.models import Task, TaskStatus, TaskStatusHistory

logger = logging.getLogger('tasks_automation')

NON_OVERDUE_TARGET_STATUSES = [
    TaskStatus.PENDING,
    TaskStatus.IN_PROGRESS,
]


@dataclass(frozen=True)
class OverdueProcessingResult:
    checked_at: datetime
    matched_count: int
    updated_count: int
    updated_task_ids: list[int]
    dry_run: bool


def process_overdue_tasks(
    dry_run: bool = False,
    reference_time: Optional[datetime] = None,
) -> OverdueProcessingResult:
    """
    Find all tasks whose due_date is earlier than the current UTC time and
    whose status is neither DONE, CLOSED, nor already OVERDUE, then transition
    them to OVERDUE atomically and record task_status_histories entries.
    """
    current_time = reference_time or timezone.now()
    if timezone.is_naive(current_time):
        current_time = timezone.make_aware(current_time, timezone.utc)

    with transaction.atomic():
        overdue_candidates = list(
            Task.objects.select_for_update()
            .filter(
                due_date__lt=current_time,
                status__in=NON_OVERDUE_TARGET_STATUSES,
            )
            .order_by('id')
        )

        matched_count = len(overdue_candidates)
        if matched_count == 0:
            logger.info('Overdue scan completed at %s: 0 tasks matched.', current_time.isoformat())
            return OverdueProcessingResult(
                checked_at=current_time,
                matched_count=0,
                updated_count=0,
                updated_task_ids=[],
                dry_run=dry_run,
            )

        if dry_run:
            candidate_ids = [task.id for task in overdue_candidates]
            logger.info(
                'Dry-run overdue scan at %s: %d task(s) would be marked OVERDUE: %s',
                current_time.isoformat(),
                matched_count,
                candidate_ids,
            )
            return OverdueProcessingResult(
                checked_at=current_time,
                matched_count=matched_count,
                updated_count=0,
                updated_task_ids=candidate_ids,
                dry_run=True,
            )

        updated_ids: list[int] = []
        history_records: list[TaskStatusHistory] = []

        for task in overdue_candidates:
            previous_status = task.status
            task.status = TaskStatus.OVERDUE
            task.updated_at = current_time
            task.save(update_fields=['status', 'updated_at'])

            history_records.append(
                TaskStatusHistory(
                    task=task,
                    changed_by=None,
                    old_status=previous_status,
                    new_status=TaskStatus.OVERDUE,
                    remarks='Automatically marked OVERDUE by scheduled overdue processor.',
                    created_at=current_time,
                )
            )
            updated_ids.append(task.id)

        TaskStatusHistory.objects.bulk_create(history_records)

        logger.info(
            'Overdue scan at %s: marked %d task(s) OVERDUE: %s',
            current_time.isoformat(),
            len(updated_ids),
            updated_ids,
        )

        return OverdueProcessingResult(
            checked_at=current_time,
            matched_count=matched_count,
            updated_count=len(updated_ids),
            updated_task_ids=updated_ids,
            dry_run=False,
        )
