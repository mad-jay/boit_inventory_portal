from django.utils import timezone

from .models import Employee


class ApplyDueEmployeeDeactivationsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        Employee.objects.filter(
            is_active=True,
            deactivation_date__lte=timezone.localdate()
        ).update(is_active=False)
        return self.get_response(request)
