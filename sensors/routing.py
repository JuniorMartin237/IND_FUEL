"""
Configuration du routage WebSocket pour l'application sensors.
"""
from django.urls import re_path
from . import consumers

# Liste des routes WebSocket
websocket_urlpatterns = [
    # Route pour les données capteurs temps réel
    re_path(r'ws/sensors/$', consumers.SensorConsumer.as_asgi()),
]