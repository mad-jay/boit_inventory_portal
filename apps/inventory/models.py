from django.db import models


class Category(models.Model):

    category_name = models.CharField(
        max_length=100,
        unique=True
    )

    description = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.category_name

    class Meta:
        ordering = ['category_name']


class Asset(models.Model):

    STATUS_CHOICES = [
        ('AVAILABLE', 'Available'),
        ('ASSIGNED', 'Assigned'),
        ('MAINTENANCE', 'Maintenance'),
        ('RETIRED', 'Retired'),
        ('LOST', 'Lost'),
    ]

    asset_name = models.CharField(
        max_length=150,
        blank=True
    )

    location = models.CharField(
        max_length=150,
        blank=True
    )

    asset_tag = models.CharField(
        max_length=50,
        unique=True
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='assets'
    )

    brand = models.CharField(max_length=100)

    model = models.CharField(max_length=150)

    serial_number = models.CharField(
        max_length=150,
        unique=True,
        null=True,
        blank=True
    )

    purchase_date = models.DateField(
        null=True,
        blank=True
    )

    warranty_start_date = models.DateField(
        null=True,
        blank=True
    )

    warranty_end_date = models.DateField(
        null=True,
        blank=True
    )

    warranty_provider = models.CharField(
        max_length=150,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='AVAILABLE'
    )

    remarks = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    @property
    def warranty_duration(self):
        """Human-readable warranty duration from start to end date."""
        if self.warranty_start_date and self.warranty_end_date:
            days = (self.warranty_end_date - self.warranty_start_date).days
            if days >= 365:
                years = days // 365
                return f"{years} year{'s' if years > 1 else ''}"
            elif days >= 30:
                months = days // 30
                return f"{months} month{'s' if months > 1 else ''}"
            else:
                return f"{days} day{'s' if days > 1 else ''}"
        return None

    def __str__(self):
        return f"{self.asset_tag} - {self.brand} {self.model}"

    class Meta:
        ordering = ['asset_tag']