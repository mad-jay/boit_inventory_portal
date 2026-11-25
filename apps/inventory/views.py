
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied

from .models import Asset, Category
from .models import Asset
from .forms import AssetForm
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
