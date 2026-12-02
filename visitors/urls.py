from django.urls import path

from . import views

urlpatterns = [
    path('about/', views.about, name='about'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-analytics/', views.visitor_analytics, name='visitor_analytics'),
    path('receptionist-dashboard/', views.receptionist_dashboard, name='receptionist_dashboard'),
    path('reports/', views.reports, name='reports'),
    path('activity-logs/', views.activity_logs, name='activity_logs'),
    path('my-activity/', views.my_activity, name='my_activity'),
    path('visitors/', views.visitor_list, name='visitor_list'),
    path('visitors/export/<str:file_format>/', views.visitor_export, name='visitor_export'),
    path('visitors/add/', views.visitor_create, name='visitor_create'),
    path('visitors/import/', views.visitor_import, name='visitor_import'),
    path('visitors/import/preview/', views.visitor_import_preview, name='visitor_import_preview'),
    path('visitors/<int:pk>/status/', views.visitor_change_status, name='visitor_change_status'),
    path('visitors/<int:pk>/edit/', views.visitor_update, name='visitor_update'),
    path('visitors/<int:pk>/delete/', views.visitor_delete, name='visitor_delete'),
    path('visitors/<int:pk>/check-in/', views.check_in, name='check_in'),
    path('visitors/<int:pk>/check-out/', views.check_out, name='check_out'),
]
