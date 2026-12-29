
from io import BytesIO
from datetime import timedelta

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Prefetch

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from apps.inventory.models import Asset, Category
from apps.employees.models import Employee
from apps.assignments.models import Assignment

from collections import Counter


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
    ).exclude(status__in=['RETIRED', 'DISPOSED', 'LOST'])

    expiring_warranties = active_warranties.filter(
        warranty_end_date__lte=warranty_limit
    )

    expired_warranties = assets.filter(
        warranty_end_date__lt=today
    ).exclude(status__in=['RETIRED', 'DISPOSED', 'LOST'])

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

    resigned_employees = Employee.objects.filter(
        is_active=True,
        deactivation_date__gte=today,
    ).prefetch_related(
        Prefetch(
            'assignments',
            queryset=Assignment.objects.select_related('asset').order_by(
                'assigned_date', 'asset__asset_tag'
            ),
            to_attr='report_assignments',
        )
    ).order_by('employee_name')

    resigned_employee_rows = []
    for employee in resigned_employees:
        assignments = employee.report_assignments
        outstanding_count = sum(
            assignment.returned_date is None for assignment in assignments
        )
        resigned_employee_rows.append({
            'employee': employee,
            'assignments': assignments,
            'clearance_status': (
                'Pending return' if outstanding_count else
                'Cleared' if assignments else 'No assets assigned'
            ),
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
        'resigned_employee_rows': resigned_employee_rows,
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
        'resigned_employee_rows': data['resigned_employee_rows'],
        'department_summary': [
            {
                'department': dept,
                'asset_count': count
            }
            for dept, count in sorted(
                Counter(
                    a.employee.department or 'Unassigned'
                    for a in data['active_assignments']
                ).items()
            )
        ],
        'active_assignment_count': data['active_assignments'].count(),
        'active_warranty_count': data['active_warranties'].count(),
        'expiring_warranty_count': data['expiring_warranties'].count(),
        'expired_warranty_count': data['expired_warranties'].count(),
        'expiring_warranties': data['expiring_warranties'],
        'expired_warranties': data['expired_warranties'],
        'active_warranties': data['active_warranties'],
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


# ---------------------------------------------------------------------------
# PDF export (Python standard library only - no external dependencies)
# ---------------------------------------------------------------------------

def _pdf_escape(text):
    text = str(text)
    return text.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')


def _wrap(text, font_size, max_width):
    """Simple word wrap using average character width for Helvetica."""
    words = str(text).split()
    if not words:
        return ['']
    lines, current, cur_w = [], [], 0.0
    sw = font_size * 0.5
    cw = font_size * 0.5
    for word in words:
        w = len(word) * cw
        add = w + (sw if current else 0)
        if cur_w + add <= max_width:
            current.append(word)
            cur_w += add
        else:
            lines.append(' '.join(current))
            current = [word]
            cur_w = w
    lines.append(' '.join(current))
    return lines


def generate_pdf_report(data, today):
    """Build a PDF report (bytes) using only the Python standard library."""
    PAGE_W, PAGE_H = 595, 842
    MARGIN = 50
    CONTENT_W = PAGE_W - 2 * MARGIN
    BOTTOM = 55
    LH = 11.5

    pages = [{'ops': [], 'y': PAGE_H - MARGIN}]

    def cur():
        return pages[-1]

    def need(page, amount):
        if page['y'] - amount < BOTTOM:
            pages.append({'ops': [], 'y': PAGE_H - MARGIN})
        return pages[-1]

    def ops(page, *items):
        page['ops'].extend(items)

    def text(page, s, x, y, size=9, bold=False):
        name = 'F2' if bold else 'F1'
        ops(page, '0 g', 'BT', f'/{name} {size} Tf',
            f'{x:.2f} {y:.2f} Td', f'({_pdf_escape(s)}) Tj', 'ET')

    def wrap_text(page, s, x, y, size=9, bold=False):
        name = 'F2' if bold else 'F1'
        ops(page, '0 g', 'BT', f'/{name} {size} Tf')
        lines = _wrap(s, size, CONTENT_W)
        for i, line in enumerate(lines):
            ops(page, f'{x:.2f} {y - i * LH:.2f} Td',
                f'({_pdf_escape(line)}) Tj')
        ops(page, 'ET')
        return y - len(lines) * LH

    def section(page, title):
        page = need(page, LH * 3)
        ops(page, '0.8 0.8 0.8 rg')
        ops(page, f"{MARGIN:.2f} {page['y'] - 14:.2f} {CONTENT_W:.2f} 16 re f")
        ops(page, '0 g')
        text(page, title, MARGIN + 6, page['y'] - 10, size=11, bold=True)
        page['y'] -= 30
        return page

    def table(page, headers, rows, col_widths):
        est = 22
        for h in headers:
            est += LH * 2
        for row in rows:
            max_lines = 1
            for cell, w in zip(row, col_widths):
                max_lines = max(max_lines, len(_wrap(str(cell), 9, w - 12)))
            est += LH * max_lines + 8
        page = need(page, est + 30)

        x = MARGIN
        ops(page, '0.9 0.9 0.9 rg')
        ops(page, f"{x:.2f} {page['y'] - 18:.2f} {CONTENT_W:.2f} 18 re f")
        ops(page, '0 g')
        ops(page, 'BT', '/F2 9 Tf')
        y = page['y'] - 13
        for h, w in zip(headers, col_widths):
            ops(
                page,
                f'1 0 0 1 {x + 6:.2f} {y:.2f} Tm',
                f'({_pdf_escape(h)}) Tj'
            )
            x += w
        ops(page, 'ET')
        page['y'] -= 22

        for row in rows:
            cell_lines = [_wrap(str(c), 9, w - 12) for c, w in zip(row, col_widths)]
            n_lines = max(len(cl) for cl in cell_lines)
            row_h = n_lines * LH + 8
            ops(page, '0.96 0.97 0.98 rg')
            ops(page, f"{MARGIN:.2f} {page['y'] - row_h:.2f} {CONTENT_W:.2f} {row_h:.2f} re f")
            ops(page, '0 g')
            ops(page, 'BT', '/F1 9 Tf')
            yy = page['y'] - 10
            x = MARGIN
            for cell, clines, w in zip(row, cell_lines, col_widths):
                for i, line in enumerate(clines):
                    ops(
                        page,
                        f'1 0 0 1 {x + 6:.2f} {yy - i * LH:.2f} Tm',
                        f'({_pdf_escape(line)}) Tj'
                    )
                x += w
            ops(page, 'ET')
            page['y'] -= row_h
        page['y'] -= 10
        return page


    # ---------- build content ----------
    pg = cur()
    ops(pg, '0 g')
    text(pg, 'BOIT Inventory Portal - Reports & Analytics', MARGIN, pg['y'], size=16, bold=True)
    pg['y'] -= LH * 2
    text(pg, f'Generated on: {today.strftime("%d %b %Y")}', MARGIN, pg['y'], size=9)
    pg['y'] -= LH * 2.5

    pg = section(pg, 'Asset Inventory Summary')
    total = data['assets'].count()
    text(pg, f'Total Assets: {total}', MARGIN, pg['y'], size=9, bold=True)
    pg['y'] -= LH
    for status, count in data['status_summary'].items():
        text(pg, f'{status.title()}: {count}', MARGIN, pg['y'], size=9)
        pg['y'] -= LH
    pg['y'] -= LH

    pg = section(pg, 'Assets by Category')
    cat_rows = [[c.category_name, str(c.assets.count())] for c in data['category_summary']]
    pg = table(pg, ['Category', 'Total Assets'], cat_rows,
               [CONTENT_W * 0.7, CONTENT_W * 0.3])

    pg = section(pg, 'Assets by Department')
    dept_counts = {}
    for a in data['active_assignments']:
        dept = a.employee.department or 'Unassigned'
        dept_counts[dept] = dept_counts.get(dept, 0) + 1
    dept_rows = [[dept, str(count)] for dept, count in sorted(dept_counts.items())]
    pg = table(pg, ['Department', 'Total Assets'], dept_rows,
               [CONTENT_W * 0.7, CONTENT_W * 0.3])

    pg = section(pg, 'Employee Report')
    text(pg, f'Currently Assigned Equipment: {data["active_assignments"].count()}',
         MARGIN, pg['y'], size=9, bold=True)
    pg['y'] -= LH * 1.5
    emp_rows = []
    for row in data['employee_rows']:
        for a in row['assignments']:
            emp_rows.append([
                row['employee'].employee_id,
                row['employee'].employee_name,
                row['employee'].department or '-',
                a.asset.asset_tag,
                f'{a.asset.brand} {a.asset.model}',
                a.assigned_date.strftime('%d %b %Y') if a.assigned_date else '-',
            ])
    pg = table(pg,
               ['Employee ID', 'Employee Name', 'Department', 'Asset Tag', 'Asset', 'Assigned Date'],
               emp_rows,
               [CONTENT_W * 0.12, CONTENT_W * 0.16, CONTENT_W * 0.12,
                CONTENT_W * 0.14, CONTENT_W * 0.26, CONTENT_W * 0.20])

    pg = section(pg, 'Resigned Employee Asset Clearance')
    clearance_rows = []
    for row in data['resigned_employee_rows']:
        employee = row['employee']
        if not row['assignments']:
            clearance_rows.append([
                employee.employee_id,
                employee.employee_name,
                employee.department or '-',
                employee.deactivation_date.strftime('%d %b %Y'),
                '-',
                'No assets assigned',
                '-',
                row['clearance_status'],
            ])
            continue

        for assignment in row['assignments']:
            asset = assignment.asset
            asset_name = asset.asset_name or f'{asset.brand} {asset.model}'.strip()
            clearance_rows.append([
                employee.employee_id,
                employee.employee_name,
                employee.department or '-',
                employee.deactivation_date.strftime('%d %b %Y'),
                asset.asset_tag,
                asset_name,
                assignment.assigned_date.strftime('%d %b %Y') if assignment.assigned_date else '-',
                (
                    f'Returned {assignment.returned_date:%d %b %Y}'
                    if assignment.returned_date else 'Not returned'
                ) + f' / {row["clearance_status"]}',
            ])

    if not clearance_rows:
        clearance_rows.append(['-', 'No employees awaiting deactivation', '-', '-', '-', '-', '-', '-'])

    pg = table(
        pg,
        ['Employee ID', 'Employee Name', 'Department', 'Deactivation Date',
         'Asset Tag', 'Asset', 'Assigned Date', 'Return / Clearance'],
        clearance_rows,
        [CONTENT_W * 0.11, CONTENT_W * 0.15, CONTENT_W * 0.11,
         CONTENT_W * 0.13, CONTENT_W * 0.11, CONTENT_W * 0.16,
         CONTENT_W * 0.11, CONTENT_W * 0.12],
    )

    pg = section(pg, 'Warranty Report')
    text(pg, f'Active Warranties: {data["active_warranties"].count()}', MARGIN, pg['y'], size=9)
    pg['y'] -= LH
    text(pg, f'Expiring Within 30 Days: {data["expiring_warranties"].count()}',
         MARGIN, pg['y'], size=9, bold=True)
    pg['y'] -= LH
    text(pg, f'Expired Warranties: {data["expired_warranties"].count()}', MARGIN, pg['y'], size=9, bold=True)
    pg['y'] -= LH * 1.5

    pg = section(pg, 'Active Warranties')
    exp_rows = [[a.asset_tag, f'{a.brand} {a.model}',
                    (a.warranty_end_date.strftime('%d %b %Y') if a.warranty_end_date else '-'),
                    a.warranty_provider or '-'] for a in data['active_warranties']]
    pg = table(pg, ['Asset Tag', 'Asset', 'Warranty End Date', 'Provider'],
                exp_rows, [CONTENT_W * 0.15, CONTENT_W * 0.35, CONTENT_W * 0.25, CONTENT_W * 0.25])
    
    pg = section(pg, 'Warranties Expiring Within 30 Days')
    exp_rows = [[a.asset_tag, f'{a.brand} {a.model}',
                 (a.warranty_end_date.strftime('%d %b %Y') if a.warranty_end_date else '-'),
                 a.warranty_provider or '-'] for a in data['expiring_warranties']]
    pg = table(pg, ['Asset Tag', 'Asset', 'Warranty End Date', 'Provider'],
               exp_rows, [CONTENT_W * 0.15, CONTENT_W * 0.35, CONTENT_W * 0.25, CONTENT_W * 0.25])

    pg = section(pg, 'Expired Warranties')
    exp2_rows = [[a.asset_tag, f'{a.brand} {a.model}',
                  (a.warranty_end_date.strftime('%d %b %Y') if a.warranty_end_date else '-'),
                  a.warranty_provider or '-'] for a in data['expired_warranties']]
    pg = table(pg, ['Asset Tag', 'Asset', 'Warranty End Date', 'Provider'],
               exp2_rows, [CONTENT_W * 0.15, CONTENT_W * 0.35, CONTENT_W * 0.25, CONTENT_W * 0.25])

    # ---------- assemble PDF ----------
    out = bytearray(b'%PDF-1.4\n')
    offsets = {}
    obj_count = 0

    def new_obj(content):
        nonlocal obj_count
        obj_count += 1
        offsets[obj_count] = len(out)
        out.extend(f'{obj_count} 0 obj\n'.encode('ascii'))
        out.extend(content)
        out.extend(b'\nendobj\n')
        return obj_count

    n_pages = len(pages)

    # Pre-assign object numbers (PDF allows forward references):
    # 1..n_pages          -> content streams
    # n_pages+1           -> font1 (Helvetica)
    # n_pages+2           -> font2 (Helvetica-Bold)
    # n_pages+3           -> resources
    # n_pages+4           -> Pages node
    # n_pages+5 .. 2n+4   -> Page objects (Parent = n_pages+4)
    # 2n+5                -> Catalog
    # 2n+6                -> Info
    content_refs = list(range(1, n_pages + 1))
    font1_ref = n_pages + 1
    font2_ref = n_pages + 2
    resources_ref = n_pages + 3
    pages_ref = n_pages + 4
    page_refs = list(range(n_pages + 5, 2 * n_pages + 5))
    catalog_ref = 2 * n_pages + 5
    info_ref = 2 * n_pages + 6

    # content streams
    for cref, pg in zip(content_refs, pages):
        stream = b'\n'.join(
            op.encode('latin-1') for op in pg['ops']
        ) + b'\n'

        assert obj_count + 1 == cref, (
            f'Expected obj {cref}, got {obj_count + 1}'
        )

        stream_object = (
            b'<< /Length ' + str(len(stream)).encode('ascii') + b' >>\n'
            b'stream\n'
            + stream +
            b'endstream'
        )

        new_obj(stream_object)

    # fonts
    new_obj(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    new_obj(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>')

    # resources
    new_obj(
        b'<< /ProcSet [/PDF /Text] /Font << /F1 %d 0 R /F2 %d 0 R >> >>'
        % (font1_ref, font2_ref)
    )

    # Pages node
    kids = b' '.join(f'{r} 0 R'.encode('ascii') for r in page_refs)
    new_obj(b'<< /Type /Pages /Kids [' + kids + b'] /Count %d >>' % n_pages)

    # Page objects (forward-ref Parent to pages_ref)
    for cref, pref in zip(content_refs, page_refs):
        new_obj(
            b'<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %.0f %.0f] '
            b'/Contents %d 0 R /Resources %d 0 R >>'
            % (pages_ref, PAGE_W, PAGE_H, cref, resources_ref)
        )

    # Catalog
    new_obj(b'<< /Type /Catalog /Pages %d 0 R >>' % pages_ref)

    # Info
    new_obj(b'<< /Title (BOIT Inventory Report) /Producer (BOIT Inventory Portal) >>')

    # xref
    xref_offset = len(out)
    out += b'xref\n'
    out += f'0 {obj_count + 1}\n'.encode('ascii')
    out += b'0000000000 65535 f \n'
    for obj_num in range(1, obj_count + 1):
        out += f'{offsets[obj_num]:010d} 00000 n \n'.encode('ascii')

    # trailer
    out += b'trailer\n'
    out += b'<< /Size %d /Root %d 0 R /Info %d 0 R >>\n' % (obj_count + 1, catalog_ref, info_ref)
    out += b'startxref\n'
    out += f'{xref_offset}\n'.encode('ascii')
    out += b'%%EOF\n'

    return bytes(out)


@login_required
def export_reports_pdf(request):
    data = get_report_data()
    pdf_bytes = generate_pdf_report(data, data['today'])
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="boit_inventory_report_{data["today"]}.pdf"'
    )
    return response
