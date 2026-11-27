from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):

    ROLE_CHOICES = [
        ('ADMIN', 'Admin'),
        ('IT_STAFF', 'IT Staff'),
        ('VIEWER', 'Viewer'),
    ]

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='VIEWER'
    )

    def save(self, *args, **kwargs):

        # Allow BOIT Admin users to access Django Administration.
        if self.role == 'ADMIN':
            self.is_staff = True

        super().save(*args, **kwargs)

    def __str__(self):
        return self.username