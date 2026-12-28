
from django.urls import path
from . import views

urlpatterns = [

    path(
        '',
        views.asset_list,
        name='asset_list'
    ),

    path(
        'add/',
        views.asset_create,
        name='asset_create'
    ),

    path(
        '<int:pk>/',
        views.asset_detail,
        name='asset_detail'
    ),

    path(
        '<int:pk>/edit/',
        views.asset_update,
        name='asset_update'
    ),

    path(
        '<int:pk>/retire/',
        views.asset_retire,
        name='asset_retire'
    ),

    path(
        '<int:pk>/dispose/',
        views.asset_dispose,
        name='asset_dispose'
    ),

    path(
        '<int:pk>/change-status/',
        views.asset_change_status,
        name='asset_change_status'
    ),

    path('<int:asset_pk>/warranty-claims/add/', views.warranty_claim_form, name='warranty_claim_add'),
    path('<int:asset_pk>/warranty-claims/<int:claim_pk>/edit/', views.warranty_claim_form, name='warranty_claim_edit'),
    path('<int:asset_pk>/service-records/add/', views.service_record_form, name='service_record_add'),
    path('<int:asset_pk>/service-records/<int:record_pk>/edit/', views.service_record_form, name='service_record_edit'),

]
