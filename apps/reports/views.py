
from io import BytesIO
from datetime import timedelta

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils import timezone

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from apps.inventory.models import Asset, Category
from apps.employees.models import Employee
from apps.assignments.models import Assignment


def get_report_data():
    today = timezone.localdate()
    warranty_limit = today + timedelta(days=30)

    assets = Asset.objects.select_related(
        'category'
    ).all().order_by('asset_tag')

    employees = Employee.objects.prefetch_related(
        'assignments__asset'
    ).order_by('employee_name')

    active_assignments = Assignment.objects.select_related(
        'asset',
        'employee',
        'assigned_by'
    ).filter(
        returned_date__isnull=True
    ).order_by('employee__employee_name')

    active_warranties = assets.filter(
        warranty_end_date__gte=today
    ).exclude(status__in=['RETIRED', 'LOST'])

    expiring_warranties = active_warranties.filter(
        warranty_end_date__lte=warranty_limit
    )

    expired_warranties = assets.filter(
        warranty_end_date__lt=today
    ).exclude(status__in=['RETIRED', 'LOST'])

    category_summary = Category.objects.all().order_by(
        'category_name'
    )

    status_summary = {
        status: assets.filter(status=status).count()
        for status, label in Asset.STATUS_CHOICES
    }

    employee_rows = []

    for employee in employees:
        assignments = active_assignments.filter(
            employee=employee
        )

        employee_rows.append({
            'employee': employee,
            'assignments': assignments,
        })

    return {
        'today': today,
        'assets': assets,
        'employees': employees,
        'active_assignments': active_assignments,
        'active_warranties': active_warranties,
        'expiring_warranties': expiring_warranties,
        'expired_warranties': expired_warranties,
        'category_summary': category_summary,
        'status_summary': status_summary,
        'employee_rows': employee_rows,
    }


@login_required
def report_dashboard(request):
    data = get_report_data()

    context = {
        'today': data['today'],
        'total_assets': data['assets'].count(),
        'category_summary': [
            {
                'category': category,
                'asset_count': category.assets.count(),
            }
            for category in data['category_summary']
        ],
        'status_summary': data['status_summary'],
        'employee_rows': data['employee_rows'],
        'active_assignment_count': data['active_assignments'].count(),
        'active_warranty_count': data['active_warranties'].count(),
        'expiring_warranty_count': data['expiring_warranties'].count(),
        'expired_warranty_count': data['expired_warranties'].count(),
        'expiring_warranties': data['expiring_warranties'],
        'expired_warranties': data['expired_warranties'],
    }

    return render(
        request,
        'reports/report_dashboard.html',
        context
    )


def style_worksheet(ws):
    header_fill = PatternFill(
        fill_type='solid',
        fgColor='1F4E78'
    )

    for cell in ws[1]:
        cell.font = Font(
            bold=True,
            color='FFFFFF'
        )
        cell.fill = header_fill
        cell.alignment = Alignment(
            horizontal='center'
        )

    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)

        for cell in column:
            if cell.value is not None:
                max_length = max(
                    max_length,
                    len(str(cell.value))
                )

        ws.column_dimensions[column_letter].width = min(
            max_length + 3,
            40
        )


@login_required
def export_reports(request):
    data = get_report_data()

    workbook = Workbook()

    # -----------------------------
    # SHEET 1: ASSET INVENTORY
    # -----------------------------

    asset_sheet = workbook.active
    asset_sheet.title = 'Asset Inventory'

    asset_sheet.append([
        'Asset Tag',
        'Asset Name',
        'Category',
        'Brand',
        'Model',
        'Serial Number',
        'Location',
        'Status',
        'Purchase Date',
        'Warranty End Date',
        'Warranty Provider',
        'Remarks',
    ])

    for asset in data['assets']:
        asset_sheet.append([
            asset.asset_tag,
            asset.asset_name,
            asset.category.category_name,
            asset.brand,
            asset.model,
            asset.serial_number,
            asset.location,
            asset.get_status_display(),
            asset.purchase_date,
            asset.warranty_end_date,
            asset.warranty_provider,
            asset.remarks,
        ])

    style_worksheet(asset_sheet)

    # -----------------------------
    # SHEET 2: EMPLOYEE EQUIPMENT
    # -----------------------------

    employee_sheet = workbook.create_sheet(
        title='Employee Equipment'
    )

    employee_sheet.append([
        'Employee ID',
        'Employee Name',
        'Department',
        'Email',
        'Phone',
        'Asset Tag',
        'Asset Name',
        'Brand',
        'Model',
        'Assigned Date',
        'Assigned By',
    ])

    for assignment in data['active_assignments']:
        employee_sheet.append([
            assignment.employee.employee_id,
            assignment.employee.employee_name,
            assignment.employee.department,
            assignment.employee.email,
            assignment.employee.phone,
            assignment.asset.asset_tag,
            assignment.asset.asset_name,
            assignment.asset.brand,
            assignment.asset.model,
            assignment.assigned_date,
            assignment.assigned_by.get_full_name()
            or assignment.assigned_by.username,
        ])

    style_worksheet(employee_sheet)

    # -----------------------------
    # SHEET 3: WARRANTY REPORT
    # -----------------------------

    warranty_sheet = workbook.create_sheet(
        title='Warranty Report'
    )

    warranty_sheet.append([
        'Asset Tag',
        'Asset Name',
        'Category',
        'Brand',
        'Model',
        'Warranty Start Date',
        'Warranty End Date',
        'Warranty Provider',
        'Warranty Status',
    ])

    for asset in data['active_warranties']:
        warranty_status = (
            'Expiring Soon'
            if asset.warranty_end_date <= (
                data['today'] + timedelta(days=30)
            )
            else 'Active'
        )

        warranty_sheet.append([
            asset.asset_tag,
            asset.asset_name,
            asset.category.category_name,
            asset.brand,
            asset.model,
            asset.warranty_start_date,
            asset.warranty_end_date,
            asset.warranty_provider,
            warranty_status,
        ])

    for asset in data['expired_warranties']:
        warranty_sheet.append([
            asset.asset_tag,
            asset.asset_name,
            asset.category.category_name,
            asset.brand,
            asset.model,
            asset.warranty_start_date,
            asset.warranty_end_date,
            asset.warranty_provider,
            'Expired',
        ])

    style_worksheet(warranty_sheet)

    # -----------------------------
    # RETURN EXCEL FILE
    # -----------------------------

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    response = HttpResponse(
        output.getvalue(),
        content_type=(
            'application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.sheet'
        )
    )

    filename = (
        f"boit_inventory_report_{data['today']}.xlsx"
    )

    response['Content-Disposition'] = (
        f'attachment; filename="{filename}"'
    )

    return response
