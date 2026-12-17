
from django.urls import path
from . import views

urlpatterns = [
    path('', views.report_dashboard, name='report_dashboard'),
    path('export/', views.export_reports, name='export_reports'),
    path('export/pdf/', views.export_reports_pdf, name='export_reports_pdf'),
]
