from django.contrib import admin
from .models import Assignment


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):

    list_display = (
        'asset',
        'employee',
        'assigned_by',
        'assigned_date',
        'returned_date',
    )

    list_filter = (
        'assigned_date',
        'returned_date',
    )