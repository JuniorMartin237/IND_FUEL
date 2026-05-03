from django.urls import path

from ind_fuel import settings
from . import views
from django.conf.urls.static import static

urlpatterns = [
    # Pages HTML
    path('', views.dashboard, name='dashboard'),
    path('fuels/', views.fuels_page, name='fuels_page'),
    path('recommendations/', views.recommendations_page, name='recommendations_page'),
    path('users/', views.users_page, name='users_page'),
    path('logs/', views.logs_page, name='logs_page'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # API Données générales
    path('api/recent/', views.get_recent_data, name='recent_data'),
    path('api/kpi/', views.get_kpi, name='kpi'),
    path('api/top-alerts/', views.get_top_alerts, name='top_alerts'),
    path('api/recommendations/', views.get_alert_recommendations, name='recommendations'),
    path('api/resources/', views.get_system_resources, name='resources'),
    
    # Gestion des fuels
    path('api/fuels/', views.get_fuels, name='fuels_list'),
    path('api/fuel/<int:fuel_id>/', views.get_fuel_detail, name='fuel_detail'),
    path('api/stopped-fuels/', views.get_stopped_fuels, name='stopped_fuels'),
    path('api/fuels/<int:fuel_id>/toggle/', views.toggle_fuel, name='toggle_fuel'),
    
    # Gestion des utilisateurs (Admin)
    path('api/users/', views.get_all_users, name='get_users'),
    path('api/users/create/', views.create_user, name='create_user'),
    path('api/users/<int:user_id>/update/', views.update_user, name='update_user'),
    path('api/users/<int:user_id>/toggle/', views.toggle_user_active, name='toggle_user'),
    
    # Gestion des logs
    path('api/logs/', views.get_activity_logs, name='get_logs'),
    path('api/logs/export/', views.export_logs_csv, name='export_logs_csv'),
    path('api/logs/stats/', views.get_logs_stats, name='get_logs_stats'),
    
    # Export
    path('api/export/csv/', views.export_fuels_csv, name='export_csv'),
] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)