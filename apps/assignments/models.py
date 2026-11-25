from django.db import models
from django.conf import settings


class Assignment(models.Model):

    asset = models.ForeignKey(
        'inventory.Asset',
        on_delete=models.PROTECT,
        related_name='assignments'
    )

    employee = models.ForeignKey(
        'employees.Employee',
        on_delete=models.PROTECT,
        related_name='assignments'
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_assignments'
    )

    assigned_date = models.DateField()

    returned_date = models.DateField(
        null=True,
        blank=True
    )

    remarks = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.asset.asset_tag} - {self.employee.employee_name}"

    @property
    def is_active(self):
        return self.returned_date is None

    class Meta:
        ordering = ['-assigned_date']