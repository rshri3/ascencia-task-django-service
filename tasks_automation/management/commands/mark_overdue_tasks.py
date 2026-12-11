import logging

from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError

from tasks_automation.services import process_overdue_tasks

logger = logging.getLogger('tasks_automation')


class Command(BaseCommand):
    help = 'Mark tasks with due_date in the past (not DONE/CLOSED) as OVERDUE and log status history.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Report tasks that would be marked OVERDUE without modifying the database.',
        )

    def handle(self, *args, **options):
        dry_run = bool(options.get('dry_run'))

        try:
            result = process_overdue_tasks(dry_run=dry_run)
        except DatabaseError as exc:
            logger.exception('Database error while processing overdue tasks.')
            raise CommandError(f'Database error while processing overdue tasks: {exc}') from exc
        except Exception as exc:
            logger.exception('Unexpected error while processing overdue tasks.')
            raise CommandError(f'Unexpected error while processing overdue tasks: {exc}') from exc

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f'[DRY RUN] {result.matched_count} overdue task(s) detected: {result.updated_task_ids}'
                )
            )
            return

        self.stdout.write(
            self.style.SUCCESS(
                f'Processed overdue tasks at {result.checked_at.isoformat()}: '
                f'{result.updated_count} task(s) marked OVERDUE.'
            )
        )
