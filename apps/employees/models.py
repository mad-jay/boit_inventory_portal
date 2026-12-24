from django.db import models
from django.conf import settings


class Employee(models.Model):

    employee_id = models.CharField(
        max_length=50,
        unique=True
    )

    employee_name = models.CharField(
        max_length=150
    )

    department = models.CharField(
        max_length=100,
        blank=True
    )

    email = models.EmailField(
        blank=True
    )

    phone = models.CharField(
        max_length=30,
        blank=True
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employee'
    )

    is_active = models.BooleanField(default=True)

    deactivation_date = models.DateField(
        null=True,
        blank=True,
        help_text='Employee remains active through this date.'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.employee_id} - {self.employee_name}"

    class Meta:
        ordering = ['employee_name']
