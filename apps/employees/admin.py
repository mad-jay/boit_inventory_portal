from django.contrib import admin
from .models import Employee


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):

    list_display = (
        'employee_id',
        'employee_name',
        'department',
        'email',
        'is_active',
    )

    search_fields = (
        'employee_id',
        'employee_name',
        'email',
    )