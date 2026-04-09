import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async

class SensorConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.channel_layer.group_add("sensors_group", self.channel_name)
        await self.accept()
        print("✅ WebSocket connecté - Monitoring multi-fuel")

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("sensors_group", self.channel_name)
        print("🔌 WebSocket déconnecté")

    async def receive(self, text_data):
        data = json.loads(text_data)
        
        # Stocker en base avec le fuel associé
        await self.save_sensor_data(data)
        
        # Diffuser à tous les clients
        await self.channel_layer.group_send(
            "sensors_group",
            {
                'type': 'send_sensor_data',
                'data': data
            }
        )

    async def send_sensor_data(self, event):
        await self.send(text_data=json.dumps(event['data']))
    
    @database_sync_to_async
    def save_sensor_data(self, data):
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