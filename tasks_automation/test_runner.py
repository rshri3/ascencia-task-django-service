from django.apps import apps
from django.db import connections
from django.test.runner import DiscoverRunner


class ManagedModelTestRunner(DiscoverRunner):
    """
    Create schema for unmanaged Laravel-owned models inside the isolated
    Django test database during test runs without altering production migrations.
    """

    def setup_databases(self, **kwargs):
        old_config = super().setup_databases(**kwargs)

        unmanaged_models = [
            model
            for model in apps.get_app_config('tasks_automation').get_models()
            if not model._meta.managed
        ]

        for connection_name in connections:
            connection = connections[connection_name]
            existing_tables = set(connection.introspection.table_names())
            with connection.schema_editor() as schema_editor:
                for model in unmanaged_models:
                    if model._meta.db_table not in existing_tables:
                        schema_editor.create_model(model)

        return old_config
