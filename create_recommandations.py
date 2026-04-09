import os
import sys
import django

sys.path.append('/home/junior/Documents/pipeline_fuel')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ind_fuel.settings')
django.setup()

from sensors.models import Alert

recommendations = [
    {
        'alert_type': 'pressure_low',
        'severity': 2,
        'title': '⚠️ Pression basse détectée',
        'description': 'La pression descend en dessous du seuil critique (2.0 bar)',
        'recommended_action': 'Vérifier les pompes d\'alimentation. Augmenter le débit si possible. Contrôler les fuites.'
    },
    {
        'alert_type': 'pressure_high',
        'severity': 3,
        'title': '🚨 Pression haute critique',
        'description': 'La pression dépasse le seuil maximum (3.0 bar)',
        'recommended_action': 'URGENT : Réduire immédiatement le débit. Vérifier les clapets anti-retour. Risque d\'éclatement.'
    },
    {
        'alert_type': 'flow_low',
        'severity': 2,
        'title': '⚠️ Débit insuffisant',
        'description': 'Le débit est inférieur à 100 m³/h',
        'recommended_action': 'Vérifier les filtres. Contrôler l\'obstruction des canalisations. Augmenter la puissance des pompes.'
    },
    {
        'alert_type': 'flow_high',
        'severity': 2,
        'title': '⚠️ Débit excessif',
        'description': 'Le dépasse 140 m³/h',
        'recommended_action': 'Réduire l\'ouverture des vannes. Surveiller l\'usure prématurée des équipements.'
    },
    {
        'alert_type': 'temperature_low',
        'severity': 1,
        'title': 'ℹ️ Température basse',
        'description': 'Température inférieure à 42°C',
        'recommended_action': 'Vérifier les systèmes de chauffage. Surveiller la viscosité du fuel.'
    },
    {
        'alert_type': 'temperature_high',
        'severity': 3,
        'title': '🚨 Surchauffe critique',
        'description': 'Température supérieure à 50°C',
        'recommended_action': 'URGENT : Activer le refroidissement d\'urgence. Risque de dégradation du fuel et d\'incendie.'
    }
]

for rec in recommendations:
    obj, created = Alert.objects.get_or_create(
        alert_type=rec['alert_type'],
        defaults=rec
    )
    if created:
        print(f"✅ Ajouté : {rec['title']}")

print("🎯 Recommandations chargées !")