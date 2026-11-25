from django.contrib import admin
from .models import Category, Asset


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