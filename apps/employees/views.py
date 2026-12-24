from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.views.decorators.http import require_POST
from django.utils import timezone
from django import forms

from .models import Employee
from .forms import EmployeeForm

from apps.accounts.decorators import role_required
from apps.assignments.models import Assignment


class DeactivationDateForm(forms.Form):
    deactivation_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )


@login_required
def employee_list(request):

    employees = Employee.objects.all()

    search = request.GET.get('search', '').strip()
    status = request.GET.get('status', '')

    # Search employees
    if search:
        employees = employees.filter(
            Q(employee_id__icontains=search) |
            Q(employee_name__icontains=search) |
            Q(department__icontains=search) |
            Q(email__icontains=search)
        )

    # Filter active/inactive employees
    if status == 'active':
        employees = employees.filter(is_active=True)

    elif status == 'inactive':
        employees = employees.filter(is_active=False)

    # Pagination
    paginator = Paginator(employees, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj': page_obj,
        'search': search,
        'selected_status': status,
    }

    return render(
        request,
        'employees/employee_list.html',
        context
    )


@login_required
@role_required('ADMIN', 'IT_STAFF')
def employee_create(request):

    if request.method == 'POST':
        form = EmployeeForm(request.POST)

        if form.is_valid():
            employee = form.save()

            messages.success(
                request,
                f'Employee {employee.employee_name} added successfully.'
            )

            return redirect('employee_list')

    else:
        form = EmployeeForm()

    return render(
        request,
        'employees/employee_form.html',
        {
            'form': form,
            'page_title': 'Add Employee',
        }
    )

@login_required
def employee_detail(request, pk):

    employee = get_object_or_404(Employee, pk=pk)

    assignments = Assignment.objects.filter(
        employee=employee
    ).select_related(
        'asset',
        'asset__category',
        'assigned_by'
    ).order_by('-assigned_date')

    active_assignments = assignments.filter(
        returned_date__isnull=True
    )

    context = {
        'employee': employee,
        'assignments': assignments,
        'active_assignments': active_assignments,
        'today': timezone.localdate(),
    }

    return render(
        request,
        'employees/employee_detail.html',
        context
    )


@login_required
@role_required('ADMIN', 'IT_STAFF')
def employee_update(request, pk):

    employee = get_object_or_404(Employee, pk=pk)

    if request.method == 'POST':
        form = EmployeeForm(request.POST, instance=employee)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Employee information updated successfully.'
            )

            return redirect(
                'employee_detail',
                pk=employee.pk
            )

    else:
        form = EmployeeForm(instance=employee)

    return render(
        request,
        'employees/employee_form.html',
        {
            'form': form,
            'page_title': 'Edit Employee',
            'employee': employee,
        }
    )


@login_required
@role_required('ADMIN', 'IT_STAFF')
@require_POST
def employee_toggle_active(request, pk):

    employee = get_object_or_404(Employee, pk=pk)

    if employee.is_active:
        form = DeactivationDateForm(request.POST)
        if not form.is_valid():
            messages.error(request, 'Choose a valid deactivation date.')
        elif form.cleaned_data['deactivation_date'] < timezone.localdate():
            messages.error(request, 'Deactivation date cannot be in the past.')
        else:
            employee.deactivation_date = form.cleaned_data['deactivation_date']
            employee.is_active = employee.deactivation_date > timezone.localdate()
            employee.save(update_fields=['deactivation_date', 'is_active'])
            messages.success(
                request,
                f'Deactivation scheduled for {employee.deactivation_date:%d %b %Y}.'
                if employee.is_active else 'Employee deactivated today.'
            )

    else:
        employee.is_active = True
        employee.deactivation_date = None
        employee.save(update_fields=['is_active', 'deactivation_date'])

        messages.success(
            request,
            'Employee activated successfully.'
        )

    return redirect(
        'employee_detail',
        pk=employee.pk
    )
