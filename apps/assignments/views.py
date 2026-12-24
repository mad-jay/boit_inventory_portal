from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Assignment, AssignmentAccessory
from .forms import AssignmentForm, ReturnAssignmentForm

from apps.inventory.models import Asset
from apps.employees.models import Employee
from apps.accounts.decorators import role_required

import mimetypes
import os

from django.http import FileResponse, Http404


@login_required
def assignment_list(request):

    assignments = Assignment.objects.select_related(
        'asset',
        'asset__category',
        'employee',
        'assigned_by'
    )

    search = request.GET.get('search', '').strip()
    status = request.GET.get('status', '')

    if search:
        assignments = assignments.filter(
            Q(asset__asset_tag__icontains=search) |
            Q(employee__employee_id__icontains=search) |
            Q(employee__employee_name__icontains=search)
        )

    if status == 'active':
        assignments = assignments.filter(
            returned_date__isnull=True
        )

    elif status == 'returned':
        assignments = assignments.filter(
            returned_date__isnull=False
        )

    paginator = Paginator(assignments, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(
        request,
        'assignments/assignment_list.html',
        {
            'page_obj': page_obj,
            'search': search,
            'selected_status': status,
        }
    )


@login_required
@role_required('ADMIN', 'IT_STAFF')
def assignment_create(request):

    if request.method == 'POST':
        form = AssignmentForm(request.POST)

        if form.is_valid():

            try:
                with transaction.atomic():

                    asset = Asset.objects.select_for_update().get(
                        pk=form.cleaned_data['asset'].pk
                    )

                    employee = Employee.objects.select_for_update().get(
                        pk=form.cleaned_data['employee'].pk
                    )

                    if asset.status != 'AVAILABLE':
                        raise ValueError(
                            'This equipment is no longer available.'
                        )

                    if not employee.is_active:
                        raise ValueError(
                            'This employee is inactive.'
                        )

                    has_active_assignment = Assignment.objects.filter(
                        asset=asset,
                        returned_date__isnull=True
                    ).exists()

                    if has_active_assignment:
                        raise ValueError(
                            'This equipment already has an active assignment.'
                        )

                    assignment = form.save(commit=False)
                    assignment.asset = asset
                    assignment.employee = employee
                    assignment.assigned_by = request.user
                    assignment.save()

                    accessory_names = form.cleaned_data['accessories'].splitlines()
                    for name in dict.fromkeys(
                        item.strip() for item in accessory_names if item.strip()
                    ):
                        AssignmentAccessory.objects.create(
                            assignment=assignment,
                            name=name
                        )

                    asset.status = 'ASSIGNED'
                    asset.save(update_fields=['status', 'updated_at'])

                messages.success(
                    request,
                    'Equipment assigned successfully.'
                )

                return redirect('assignment_list')

            except (ValueError, Asset.DoesNotExist, Employee.DoesNotExist) as error:
                messages.error(request, str(error))

    else:
        form = AssignmentForm()
        # Pre-select the asset if passed via query string (?asset=<pk>)
        asset_id = request.GET.get('asset')
        if asset_id:
            form.fields['asset'].initial = asset_id

    return render(
        request,
        'assignments/assignment_form.html',
        {
            'form': form,
            'page_title': 'Assign Equipment',
        }
    )


@login_required
@role_required('ADMIN', 'IT_STAFF')
def assignment_return(request, pk):

    assignment = get_object_or_404(
        Assignment.objects.select_related('asset', 'employee'),
        pk=pk
    )

    if assignment.returned_date is not None:
        messages.warning(
            request,
            'This equipment has already been returned.'
        )
        return redirect('assignment_list')

    if request.method == 'POST':

        form = ReturnAssignmentForm(
            request.POST,
            request.FILES,
            assignment=assignment
        )

        if form.is_valid():

            try:
                with transaction.atomic():

                    locked_assignment = Assignment.objects.select_for_update().get(
                        pk=assignment.pk
                    )

                    if locked_assignment.returned_date is not None:
                        raise ValueError(
                            'This assignment has already been returned.'
                        )

                    asset = Asset.objects.select_for_update().get(
                        pk=locked_assignment.asset_id
                    )

                    locked_assignment.returned_date = form.cleaned_data[
                        'returned_date'
                    ]
                    locked_assignment.return_condition = form.cleaned_data['return_condition']
                    locked_assignment.return_condition_notes = form.cleaned_data['return_condition_notes']
                    locked_assignment.supporting_document = form.cleaned_data['supporting_document']
                    locked_assignment.save(update_fields=[
                        'returned_date', 'return_condition', 'return_condition_notes',
                        'supporting_document'
                    ])

                    returned_accessory_ids = list(
                        form.cleaned_data['returned_accessories'].values_list(
                            'pk', flat=True
                        )
                    )
                    if returned_accessory_ids:
                        locked_assignment.accessories.filter(
                            pk__in=returned_accessory_ids
                        ).update(returned=True)

                    asset.status = (
                        'AVAILABLE' if locked_assignment.return_condition == 'GOOD'
                        else 'MAINTENANCE'
                    )
                    asset.save(update_fields=['status', 'updated_at'])

                messages.success(
                    request,
                    'Equipment returned successfully.'
                )

                return redirect('assignment_detail', pk=locked_assignment.pk)

            except ValueError as error:
                messages.error(request, str(error))

    else:
        form = ReturnAssignmentForm(assignment=assignment)

    return render(
        request,
        'assignments/return_form.html',
        {
            'form': form,
            'assignment': assignment,
        }
    )


@login_required
def assignment_detail(request, pk):
    assignment = get_object_or_404(
        Assignment.objects.select_related(
            'asset', 'asset__category', 'employee', 'assigned_by'
        ).prefetch_related('accessories'),
        pk=pk
    )
    return render(
        request,
        'assignments/assignment_detail.html',
        {'assignment': assignment}
    )

@login_required
def assignment_supporting_document(request, pk):

    assignment = get_object_or_404(
        Assignment,
        pk=pk
    )

    if not assignment.supporting_document:
        raise Http404("Supporting document not found.")

    try:
        file_handle = assignment.supporting_document.open('rb')
    except (FileNotFoundError, OSError):
        raise Http404("Supporting document file does not exist.")

    content_type, _ = mimetypes.guess_type(
        assignment.supporting_document.name
    )

    # Allow images and PDF to open in the browser.
    allowed_types = [
        'image/jpeg',
        'image/png',
        'image/gif',
        'image/webp',
        'application/pdf',
    ]

    if content_type not in allowed_types:
        content_type = 'application/octet-stream'
        as_attachment = True
    else:
        as_attachment = False

    response = FileResponse(
        file_handle,
        content_type=content_type,
        as_attachment=as_attachment,
        filename=os.path.basename(
            assignment.supporting_document.name
        )
    )

    response['X-Content-Type-Options'] = 'nosniff'

    return response