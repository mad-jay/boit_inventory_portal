
import base64
import io

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.db.models import Q
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

import qrcode

from .models import Asset, Category, WarrantyClaim, ServiceRecord
from .forms import AssetForm, AssetStatusForm, WarrantyClaimForm, ServiceRecordForm
from apps.accounts.decorators import role_required


# --------------------------------
# ASSET LIST
# --------------------------------

@login_required
def asset_list(request):

    assets = Asset.objects.select_related(
        'category'
    ).all()

    search = request.GET.get('search', '').strip()
    category = request.GET.get('category', '')
    status = request.GET.get('status', '')

    if search:
        assets = assets.filter(
            Q(asset_tag__icontains=search) |
            Q(asset_name__icontains=search) |
            Q(brand__icontains=search) |
            Q(model__icontains=search) |
            Q(serial_number__icontains=search)
        )

    if category:
        assets = assets.filter(category_id=category)

    if status:
        assets = assets.filter(status=status)

    assets = assets.order_by('asset_tag')

    paginator = Paginator(assets, 10)

    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'categories': Category.objects.all(),
        'search': search,
        'selected_category': category,
        'selected_status': status,
    }

    return render(
        request,
        'inventory/asset_list.html',
        context
    )


# --------------------------------
# ADD ASSET
# --------------------------------

@login_required
@role_required('ADMIN', 'IT_STAFF')
def asset_create(request):

    if request.method == 'POST':

        form = AssetForm(request.POST)

        if form.is_valid():

            asset = form.save(commit=False)
            asset.status = 'AVAILABLE'
            asset.save()

            messages.success(
                request,
                f'{asset.asset_tag} registered successfully.'
            )

            return redirect('asset_list')

    else:
        form = AssetForm()

    return render(
        request,
        'inventory/asset_form.html',
        {
            'form': form,
            'page_title': 'Register New Equipment',
        }
    )


# --------------------------------
# ASSET DETAILS
# --------------------------------


def _asset_qr_context(request, asset):
    """
    Generate a QR code linking to the production asset detail page.
    """

    asset_path = reverse('asset_detail', args=[asset.pk])

    # Use configured URL when available.
    # Otherwise, use the current request URL (useful for development).
    base_url = settings.SITE_BASE_URL

    if base_url:
        asset_url = f"{base_url}{asset_path}"
    else:
        asset_url = request.build_absolute_uri(asset_path)

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )

    qr.add_data(asset_url)
    qr.make(fit=True)

    qr_img = qr.make_image(
        fill_color="#172033",
        back_color="white"
    )

    buffer = io.BytesIO()
    qr_img.save(buffer, format="PNG")

    qr_code_data = base64.b64encode(
        buffer.getvalue()
    ).decode("utf-8")

    return {
        'qr_code_data': qr_code_data,
        'asset_url': asset_url,
    }


@login_required
def asset_detail(request, pk):

    asset = get_object_or_404(
        Asset.objects.select_related('category'),
        pk=pk
    )

    active_assignment = asset.assignments.filter(
        returned_date__isnull=True
    ).first()

    context = {
        'asset': asset,
        'active_assignment': active_assignment,
        'warranty_claims': asset.warranty_claims.all(),
        'service_records': asset.service_records.all(),
    }
    context.update(_asset_qr_context(request, asset))

    return render(request, 'inventory/asset_detail.html', context)


@login_required
@role_required('ADMIN', 'IT_STAFF')
def warranty_claim_form(request, asset_pk, claim_pk=None):
    asset = get_object_or_404(Asset, pk=asset_pk)
    claim = get_object_or_404(WarrantyClaim, pk=claim_pk, asset=asset) if claim_pk else None
    form = WarrantyClaimForm(request.POST or None, instance=claim)
    if request.method == 'POST' and form.is_valid():
        record = form.save(commit=False)
        record.asset = asset
        record.save()
        messages.success(request, 'Warranty claim saved.')
        return redirect('asset_detail', pk=asset.pk)
    return render(request, 'inventory/history_form.html', {
        'asset': asset, 'form': form,
        'page_title': 'Edit Warranty Claim' if claim else 'Add Warranty Claim',
        'cancel_url': reverse('asset_detail', args=[asset.pk]),
    })


@login_required
@role_required('ADMIN', 'IT_STAFF')
def service_record_form(request, asset_pk, record_pk=None):
    asset = get_object_or_404(Asset, pk=asset_pk)
    record = get_object_or_404(ServiceRecord, pk=record_pk, asset=asset) if record_pk else None
    form = ServiceRecordForm(request.POST or None, instance=record)
    if request.method == 'POST' and form.is_valid():
        saved_record = form.save(commit=False)
        saved_record.asset = asset
        saved_record.save()
        messages.success(request, 'Service record saved.')
        return redirect('asset_detail', pk=asset.pk)
    return render(request, 'inventory/history_form.html', {
        'asset': asset, 'form': form,
        'page_title': 'Edit Service Record' if record else 'Add Service Record',
        'cancel_url': reverse('asset_detail', args=[asset.pk]),
    })

# --------------------------------
# EDIT ASSET
# --------------------------------

@login_required
@role_required('ADMIN', 'IT_STAFF')
def asset_update(request, pk):

    asset = get_object_or_404(
        Asset,
        pk=pk
    )

    if request.method == 'POST':

        form = AssetForm(
            request.POST,
            instance=asset
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                f'{asset.asset_tag} updated successfully.'
            )

            return redirect(
                'asset_detail',
                pk=asset.pk
            )

    else:
        form = AssetForm(instance=asset)

    return render(
        request,
        'inventory/asset_form.html',
        {
            'form': form,
            'page_title': 'Edit Equipment',
            'asset': asset,
        }
    )


# --------------------------------
# CHANGE ASSET STATUS
# --------------------------------

@login_required
@role_required('ADMIN', 'IT_STAFF')
@require_POST
def asset_change_status(request, pk):

    form = AssetStatusForm(request.POST)

    if not form.is_valid():
        asset = get_object_or_404(
            Asset.objects.select_related('category'),
            pk=pk
        )

        context = {
            'asset': asset,
            'status_form': form,
        }
        context.update(_asset_qr_context(request, asset))

        return render(
            request,
            'inventory/asset_detail.html',
            context
        )

    with transaction.atomic():

        asset = get_object_or_404(
            Asset.objects.select_for_update(),
            pk=pk
        )

        new_status = form.cleaned_data['status']
        reason = form.cleaned_data['reason'].strip()

        # Do not manually change assigned assets.
        has_active_assignment = asset.assignments.filter(
            returned_date__isnull=True
        ).exists()

        if asset.status == 'ASSIGNED' or has_active_assignment:

            messages.error(
                request,
                'Please return this equipment before changing its status.'
            )

        elif asset.status in ('RETIRED', 'DISPOSED'):

            messages.error(
                request,
                'Retired or disposed equipment cannot have its status changed.'
            )

        elif asset.status == new_status:

            messages.warning(
                request,
                'The equipment already has this status.'
            )

        else:

            old_status = asset.get_status_display()
            new_status_label = dict(
                Asset.STATUS_CHOICES
            ).get(new_status, new_status)

            timestamp = timezone.localtime().strftime(
                '%Y-%m-%d %H:%M'
            )

            audit_entry = (
                f'[{timestamp}] Status changed from '
                f'{old_status} to {new_status_label}. '
                f'Reason: {reason}'
            )

            asset.status = new_status

            if asset.remarks:
                asset.remarks += '\n\n' + audit_entry
            else:
                asset.remarks = audit_entry

            asset.save(
                update_fields=[
                    'status',
                    'remarks',
                    'updated_at',
                ]
            )

            messages.success(
                request,
                f'{asset.asset_tag} status updated to {new_status_label}.'
            )

    return redirect(
        'asset_detail',
        pk=pk
    )


# --------------------------------
# RETIRE ASSET
# --------------------------------

@login_required
@role_required('ADMIN')
@require_POST
def asset_retire(request, pk):

    asset = get_object_or_404(
        Asset,
        pk=pk
    )

    if asset.status == 'ASSIGNED':
        messages.error(
            request,
            'Return the assigned equipment before retiring it.'
        )

    elif asset.status == 'RETIRED':
        messages.warning(
            request,
            'This equipment is already retired.'
        )

    else:
        asset.status = 'RETIRED'
        asset.save(update_fields=['status', 'updated_at'])

        messages.success(
            request,
            f'{asset.asset_tag} retired successfully.'
        )

    return redirect(
        'asset_detail',
        pk=asset.pk
    )


@login_required
@role_required('ADMIN')
@require_POST
def asset_dispose(request, pk):
    asset = get_object_or_404(Asset, pk=pk)

    if asset.status != 'RETIRED':
        messages.error(request, 'Only retired equipment can be disposed.')
    else:
        timestamp = timezone.localtime().strftime('%Y-%m-%d %H:%M')
        audit_entry = f'[{timestamp}] Status changed from Retired to Disposed.'
        asset.status = 'DISPOSED'
        asset.remarks = f'{asset.remarks}\n\n{audit_entry}' if asset.remarks else audit_entry
        asset.save(update_fields=['status', 'remarks', 'updated_at'])
        messages.success(request, f'{asset.asset_tag} disposed successfully.')

    return redirect('asset_detail', pk=asset.pk)
