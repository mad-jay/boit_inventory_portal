from django.contrib import admin
from .models import Category, Asset, WarrantyClaim, ServiceRecord


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'category_name')
    search_fields = ('category_name',)


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = (
        'asset_tag',
        'category',
        'brand',
        'model',
        'serial_number',
        'status',
        'warranty_end_date',
    )

    list_filter = (
        'category',
        'status',
        'warranty_end_date',
    )

    search_fields = (
        'asset_tag',
        'brand',
        'model',
        'serial_number',
    )


@admin.register(WarrantyClaim)
class WarrantyClaimAdmin(admin.ModelAdmin):
    list_display = ('asset', 'claim_date', 'claim_number', 'provider', 'status')
    list_filter = ('status', 'claim_date')
    search_fields = ('asset__asset_tag', 'claim_number', 'provider', 'description')


@admin.register(ServiceRecord)
class ServiceRecordAdmin(admin.ModelAdmin):
    list_display = ('asset', 'service_date', 'provider', 'cost')
    list_filter = ('service_date',)
    search_fields = ('asset__asset_tag', 'provider', 'description')
