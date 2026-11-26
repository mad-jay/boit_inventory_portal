
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from .models import Asset, Category
from .forms import AssetForm, AssetStatusForm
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

@login_required
def asset_detail(request, pk):

    asset = get_object_or_404(
        Asset.objects.select_related('category'),
        pk=pk
    )

    return render(
        request,
        'inventory/asset_detail.html',
        {
            'asset': asset,
        }
    )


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

        return render(
            request,
            'inventory/asset_detail.html',
            {
                'asset': asset,
                'status_form': form,
            }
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

        elif asset.status == 'RETIRED':

            messages.error(
                request,
                'Retired equipment cannot have its status changed.'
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
