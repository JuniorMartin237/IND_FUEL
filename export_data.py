import os
import sys
import django
import csv
from datetime import datetime

sys.path.append('/home/junior/Documents/pipeline_fuel')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ind_fuel.settings')
django.setup()

from sensors.models import SensorData

def export_to_csv(filename=None):
    if not filename:
        filename = f"export_sensors_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    data = SensorData.objects.all()
    
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['timestamp', 'pressure', 'flow', 'temperature'])
        
        for d in data:
            writer.writerow([d.timestamp.isoformat(), d.pressure, d.flow, d.temperature])
    
    print(f"✅ Exporté {data.count()} lignes vers {filename}")

if __name__ == "__main__":
    export_to_csv()