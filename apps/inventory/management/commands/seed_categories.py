from django.core.management.base import BaseCommand
from apps.inventory.models import Category


class Command(BaseCommand):

    help = 'Create default BOIT inventory categories'

    def handle(self, *args, **kwargs):

        categories = [
            'Laptop',
            'Monitor',
            'Server',
            'Other Equipment',
        ]

        for name in categories:
            Category.objects.get_or_create(
                category_name=name
            )

        self.stdout.write(
            self.style.SUCCESS(
                'BOIT categories created successfully.'
            )
        )