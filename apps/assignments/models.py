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

    return_condition = models.CharField(
        max_length=20,
        choices=[
            ('GOOD', 'Good condition'),
            ('DAMAGED', 'Damaged'),
            ('NOT_WORKING', 'Not working'),
        ],
        blank=True
    )

    return_condition_notes = models.TextField(blank=True)

    supporting_document = models.FileField(
        upload_to='assignment_returns/',
        blank=True,
        null=True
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


class AssignmentAccessory(models.Model):
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='accessories'
    )
    name = models.CharField(max_length=150)
    returned = models.BooleanField(default=False)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name
