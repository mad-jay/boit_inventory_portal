from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.views.decorators.http import require_POST

from .models import Employee
from .forms import EmployeeForm

from apps.accounts.decorators import role_required
from apps.assignments.models import Assignment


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

        has_active_assignments = Assignment.objects.filter(
            employee=employee,
            returned_date__isnull=True
        ).exists()

        if has_active_assignments:
            messages.error(
                request,
                'Cannot deactivate this employee. '
                'Please return all assigned equipment first.'
            )

        else:
            employee.is_active = False
            employee.save(update_fields=['is_active'])

            messages.success(
                request,
                'Employee deactivated successfully.'
            )

    else:
        employee.is_active = True
        employee.save(update_fields=['is_active'])

        messages.success(
            request,
            'Employee activated successfully.'
        )

    return redirect(
        'employee_detail',
        pk=employee.pk
    )