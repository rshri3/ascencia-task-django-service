from django.contrib import admin

from tasks_automation.models import LaravelUser, Project, Task, TaskStatusHistory


class ReadOnlyLaravelAdmin(admin.ModelAdmin):
    """Expose Laravel-owned tables in Django Admin as read-only operational views."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(LaravelUser)
class LaravelUserAdmin(ReadOnlyLaravelAdmin):
    list_display = ('id', 'name', 'email', 'role', 'is_active', 'created_at')
    list_filter = ('role', 'is_active')
    search_fields = ('name', 'email')


@admin.register(Project)
class ProjectAdmin(ReadOnlyLaravelAdmin):
    list_display = ('id', 'name', 'status', 'start_date', 'end_date', 'created_by')
    list_filter = ('status',)
    search_fields = ('name', 'description')


@admin.register(Task)
class TaskAdmin(ReadOnlyLaravelAdmin):
    list_display = ('id', 'title', 'project', 'assigned_to', 'priority', 'status', 'due_date')
    list_filter = ('status', 'priority')
    search_fields = ('title', 'description')


@admin.register(TaskStatusHistory)
class TaskStatusHistoryAdmin(ReadOnlyLaravelAdmin):
    list_display = ('id', 'task', 'old_status', 'new_status', 'changed_by', 'created_at')
    list_filter = ('new_status',)
    search_fields = ('remarks',)
