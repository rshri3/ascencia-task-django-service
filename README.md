# Ascencia Task Management System — Django Overdue Automation Service

Standalone Django 4.2 LTS automation service (Python 3.11+) that connects directly to the shared MySQL/MariaDB database owned by Laravel without duplicating tables.

## Design & Shared Database
- Models in `tasks_automation/models.py` (`LaravelUser`, `Project`, `Task`, `TaskStatusHistory`) map to `users`, `projects`, `tasks`, and `task_status_histories` with `managed = False`.
- Overdue detection runs atomically inside `tasks_automation/services.py` using timezone-aware UTC comparison (`due_date < timezone.now()`) and row-level locking (`select_for_update()`).
- Tasks with status `DONE`, `CLOSED`, or already `OVERDUE` are never overwritten.
- Every automated transition to `OVERDUE` inserts a corresponding audit entry into `task_status_histories` with `changed_by = NULL`.

## Local Setup
```bash
cd django-service
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Update `.env` with the same MySQL credentials used by `laravel-backend`.

## Manual Execution
Dry run (inspects without writing):
```bash
.venv/bin/python manage.py mark_overdue_tasks --dry-run
```

Execute overdue processing:
```bash
.venv/bin/python manage.py mark_overdue_tasks
```

## Scheduled Cron Execution
Add a cron job (`crontab -e`) to run every 5 minutes:
```cron
*/5 * * * * cd /path/to/django-service && /path/to/django-service/.venv/bin/python manage.py mark_overdue_tasks >> /path/to/django-service/logs/cron.log 2>&1
```
*(Or using system Python if installed globally: `*/5 * * * * cd /path/to/django-service && python manage.py mark_overdue_tasks`.)*

## Logging & Django Admin
- Logs are written to `logs/overdue_automation.log` (rotating 5 MB files, 5 backups) and stdout.
- Read-only Django Admin classes are registered in `tasks_automation/admin.py` for operational inspection (run `python manage.py migrate` only if you want Django's `django_admin_log`/`auth_user` tables for Django Admin login; the core automation command requires zero extra tables).

## Testing
```bash
.venv/bin/python manage.py test
```
*(Uses `tasks_automation.test_runner.ManagedModelTestRunner` to create an isolated temporary test database `ascencia_task_test_db` and tear it down automatically.)*

## Production Preparation
Copy `.env.production.example` to `.env`, set `DJANGO_DEBUG=False`, set `DJANGO_SECRET_KEY`, restrict `DJANGO_ALLOWED_HOSTS`, and configure cron with full virtual environment path.
