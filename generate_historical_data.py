import os
import sys
import django
import random
from datetime import datetime, timedelta

# Le chemin du projet
sys.path.append('/home/junior/Documents/pipeline_fuel')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ind_fuel.settings')
django.setup()

from sensors.models import SensorData

def generate_historical_data(days=7):
    """Génération des données historiques pour les 7 derniers jours"""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    current = start_date
    count = 0
    
    while current <= end_date:
        # Variation réaliste
        pressure = random.uniform(1.8, 3.2)
        flow = random.uniform(90, 150)
        temperature = random.uniform(38, 52)
        
        SensorData.objects.create(
            pressure=round(pressure, 2),
            flow=round(flow, 2),
            temperature=round(temperature, 2),
            timestamp=current
        )
        count += 1
        current += timedelta(minutes=2)  # Une mesure toutes les 2 minutes
    
    print(f"✅ {count} mesures historiques générées sur {days} jours")

if __name__ == "__main__":
    generate_historical_data(7)