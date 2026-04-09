from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('api/recent/', views.get_recent_data, name='recent_data'),
    path('api/kpi/', views.get_kpi, name='kpi'),
    path('api/fuels/', views.get_fuels_list, name='fuels_list'),
    path('api/fuels/<int:fuel_id>/toggle/', views.toggle_fuel, name='toggle_fuel'),
    path('api/export/csv/', views.export_fuels_csv, name='export_csv'),
    path('api/top-alerts/', views.get_top_alerts, name='top_alerts'),
    path('api/recommendations/', views.get_recommendations, name='recommendations'),
    path('api/stopped-fuels/', views.get_stopped_fuels, name='stopped_fuels'),
    path('api/resources/', views.get_system_resources, name='resources'),
    path('fuels/', views.fuels_page, name='fuels_page'),
    path('recommendations/', views.recommendations_page, name='recommendations_page'),
]