
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Count
from datetime import timedelta

from apps.inventory.models import Asset, Category
from apps.assignments.models import Assignment


@login_required
def dashboard_view(request):

    today = timezone.localdate()
    warranty_limit = today + timedelta(days=30)

    # -----------------------------
    # ASSET SUMMARY
    # -----------------------------

    total_assets = Asset.objects.count()

    available_assets = Asset.objects.filter(
        status='AVAILABLE'
    ).count()

    assigned_assets = Asset.objects.filter(
        status='ASSIGNED'
    ).count()

    maintenance_assets = Asset.objects.filter(
        status='MAINTENANCE'
    ).count()

    retired_assets = Asset.objects.filter(
        status='RETIRED'
    ).count()

    lost_assets = Asset.objects.filter(
        status='LOST'
    ).count()

    disposed_assets = Asset.objects.filter(
        status='DISPOSED'
    ).count()

    # -----------------------------
    # WARRANTY SUMMARY
    # -----------------------------

    active_warranty_assets = Asset.objects.filter(
        warranty_end_date__gte=today
    ).exclude(
        status__in=['RETIRED', 'DISPOSED', 'LOST']
    )

    expiring_warranty = active_warranty_assets.filter(
        warranty_end_date__lte=warranty_limit
    ).count()

    expiring_warranty_assets = active_warranty_assets.filter(
        warranty_end_date__lte=warranty_limit
    ).select_related(
        'category'
    ).order_by(
        'warranty_end_date', 'asset_tag'
    )

    expired_warranty = Asset.objects.filter(
        warranty_end_date__lt=today
    ).exclude(
        status__in=['RETIRED', 'DISPOSED', 'LOST']
    ).count()

    # -----------------------------
    # CATEGORY SUMMARY
    # -----------------------------

    category_summary = Category.objects.annotate(
        asset_count=Count('assets')
    ).order_by('category_name')

    # -----------------------------
    # RECENT ASSIGNMENTS
    # -----------------------------

    recent_assignments = Assignment.objects.select_related(
        'asset',
        'employee',
        'assigned_by'
    ).order_by(
        '-created_at'
    )[:5]

    outstanding_asset_returns = Assignment.objects.filter(
        returned_date__isnull=True,
        employee__deactivation_date__gte=today
    ).select_related(
        'asset',
        'employee'
    ).order_by(
        'assigned_date', 'asset__asset_tag'
    )

    # -----------------------------
    # RECENT ASSETS
    # -----------------------------

    recent_assets = Asset.objects.select_related(
        # 'asset_tag',
        # 'asset_name',
        'category',
        # 'status',
        # 'updated_at'
    ).order_by(
        '-updated_at'
    )[:5]

    # -----------------------------
    # CONTEXT
    # -----------------------------

    context = {
        'total_assets': total_assets,
        'available_assets': available_assets,
        'assigned_assets': assigned_assets,
        'maintenance_assets': maintenance_assets,
        'retired_assets': retired_assets,
        'lost_assets': lost_assets,
        'disposed_assets': disposed_assets,

        'expiring_warranty': expiring_warranty,
        'expiring_warranty_assets': expiring_warranty_assets,
        'expired_warranty': expired_warranty,

        'category_summary': category_summary,
        'recent_assignments': recent_assignments,
        'outstanding_asset_returns': outstanding_asset_returns,
        'recent_assets': recent_assets,

        'today': today,
    }

    return render(
        request,
        'dashboard/index.html',
        context
    )
