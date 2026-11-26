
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
        '<int:pk>/change-status/',
        views.asset_change_status,
        name='asset_change_status'
    ),

]
