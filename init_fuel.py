"""
Script utilitaire d'initialisation de la base de données.
Crée les 6 fuels prédéfinis (s'ils n'existent pas déjà).
À exécuter une fois après les migrations.
"""

import os
import sys
import django

# Configuration du contexte Django
sys.path.append('/home/junior/Documents/pipeline_fuel')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ind_fuel.settings')
django.setup()

from sensors.models import Fuel

# Liste des fuels correspondant exactement à ceux du simulateur (6 fuels)
FUELS = [
    'Fuel A - Gazoline',
    'Fuel B - Diesel',
    'Fuel C - Kérosène',
    'Fuel D - Biofuel',
    'Fuel E - Ethanol',
    'Fuel F - Hydrogène'
]

def init_fuels():
    """Crée les fuels en base si absents."""
    for fuel_name in FUELS:
        obj, created = Fuel.objects.get_or_create(name=fuel_name)
        if created:
            print(f"✅ {fuel_name} créé")
        else:
            print(f"⏭️ {fuel_name} existe déjà")

    print("🎉 Tous les fuels sont prêts !")


if __name__ == "__main__":
    init_fuels()