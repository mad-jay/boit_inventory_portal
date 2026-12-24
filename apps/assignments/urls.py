from django.urls import path
from . import views

urlpatterns = [
    path('', views.assignment_list, name='assignment_list'),
    path('assign/', views.assignment_create, name='assignment_create'),
    path('<int:pk>/return/', views.assignment_return, name='assignment_return'),

    path(
        '<int:pk>/supporting-document/',
        views.assignment_supporting_document,
        name='assignment_supporting_document'
    ),

    path('<int:pk>/', views.assignment_detail, name='assignment_detail'),
]