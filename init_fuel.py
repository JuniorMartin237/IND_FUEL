import os
import sys
import django

sys.path.append('/home/junior/Documents/pipeline_fuel')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ind_fuel.settings')
django.setup()

from sensors.models import Fuel

fuels = ['Fuel A - Gazoline', 'Fuel B - Diesel', 'Fuel C - Kérosène', 'Fuel D - Biofuel']

for fuel_name in fuels:
    Fuel.objects.get_or_create(name=fuel_name)
    print(f"✅ {fuel_name} créé")

print("🎉 Tous les fuels sont prêts !")