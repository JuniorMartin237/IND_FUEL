"""
Script pour ajouter les 2 nouveaux fuels (Fuel E - Ethanol et Fuel F - Hydrogène)
à la base de données existante.
À exécuter après avoir mis à jour le modèle Fuel si nécessaire.
"""

import os
import sys
import django

# Configuration du contexte Django
sys.path.append('/home/junior/Documents/pipeline_fuel')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ind_fuel.settings')
django.setup()

from sensors.models import Fuel

# Nouveaux fuels à ajouter
NEW_FUELS = [
    {
        'name': 'Fuel E - Ethanol',
        'fuel_type': 'Bioéthanol',
        'capacity': 1200,
        'current_stock': 800
    },
    {
        'name': 'Fuel F - Hydrogène',
        'fuel_type': 'Hydrogène liquide',
        'capacity': 800,
        'current_stock': 500
    }
]

def add_new_fuels():
    """Ajoute les nouveaux fuels en base s'ils n'existent pas."""
    print("=" * 50)
    print("Ajout des nouveaux fuels à la base de données")
    print("=" * 50)
    
    for fuel_data in NEW_FUELS:
        obj, created = Fuel.objects.get_or_create(
            name=fuel_data['name'],
            defaults={
                'fuel_type': fuel_data['fuel_type'],
                'capacity': fuel_data['capacity'],
                'current_stock': fuel_data['current_stock']
            }
        )
        if created:
            print(f"✅ {fuel_data['name']} créé avec succès")
            print(f"   - Type: {fuel_data['fuel_type']}")
            print(f"   - Capacité: {fuel_data['capacity']} m³")
            print(f"   - Stock initial: {fuel_data['current_stock']} m³")
        else:
            print(f"⏭️ {fuel_data['name']} existe déjà")
            # Mettre à jour les champs supplémentaires si nécessaire
            obj.fuel_type = fuel_data['fuel_type']
            obj.capacity = fuel_data['capacity']
            obj.current_stock = fuel_data['current_stock']
            obj.save()
            print(f"   → Mise à jour des informations")

    # Afficher tous les fuels actuels
    print("\n" + "=" * 50)
    print("Liste complète des fuels en base de données:")
    print("=" * 50)
    all_fuels = Fuel.objects.all()
    for fuel in all_fuels:
        print(f"  - {fuel.name} (ID: {fuel.id}) | Actif: {fuel.is_active}")
    
    print(f"\n🎯 Total: {all_fuels.count()} fuels disponibles")


if __name__ == "__main__":
    add_new_fuels()