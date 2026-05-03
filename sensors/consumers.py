"""
WebSocket Consumer pour la diffusion temps réel des données capteurs.
Utilisé par channels pour envoyer les données à tous les clients connectés.
"""
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async


class SensorConsumer(AsyncWebsocketConsumer):
    """
    Consumer WebSocket pour le monitoring multi-fuel.
    - Reçoit les données du simulateur
    - Les stocke en base de données
    - Les diffuse à tous les clients connectés
    """
    
    async def connect(self):
        """
        Nouvelle connexion WebSocket.
        Ajoute le client au groupe 'sensors_group' pour le broadcast.
        """
        await self.channel_layer.group_add("sensors_group", self.channel_name)
        await self.accept()
        print("✅ WebSocket connecté - Monitoring multi-fuel")

    async def disconnect(self, close_code):
        """
        Déconnexion WebSocket.
        Retire le client du groupe.
        """
        await self.channel_layer.group_discard("sensors_group", self.channel_name)
        print("🔌 WebSocket déconnecté")

    async def receive(self, text_data):
        """
        Reçoit un message du simulateur (ou d'un client).
        1. Parse les données JSON
        2. Sauvegarde en base de données
        3. Diffuse au groupe
        """
        data = json.loads(text_data)
        
        # Stockage en base de données avec le fuel associé
        await self.save_sensor_data(data)
        
        # Diffusion à tous les clients du groupe
        await self.channel_layer.group_send(
            "sensors_group",
            {
                'type': 'send_sensor_data',
                'data': data
            }
        )

    async def send_sensor_data(self, event):
        """
        Envoie les données à un client spécifique.
        Appelé automatiquement par le groupe.
        """
        await self.send(text_data=json.dumps(event['data']))
    
    @database_sync_to_async
    def save_sensor_data(self, data):
        """
        Sauvegarde les données capteurs en base de données.
        Exécuté de manière synchrone dans un thread séparé.
        """
        from .models import Fuel, SensorData
        
        fuel_name = data.get('fuel_name')
        if not fuel_name:
            return
        
        try:
            fuel = Fuel.objects.get(name=fuel_name)
            SensorData.objects.create(
                fuel=fuel,
                pressure=data['pressure'],
                flow=data['flow'],
                temperature=data['temperature']
            )
        except Fuel.DoesNotExist:
            print(f"⚠️ Fuel inconnu : {fuel_name}")