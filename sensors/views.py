from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import SensorData, Alert, Fuel
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count, Q, Avg
import csv
from django.http import HttpResponse

#Vue de la page d'accueil 
def dashboard(request):
    return render(request, 'home/index.html')

#Vue de la page de surveillance des fuels
def fuels_page(request):
    return render(request, 'home/fuels.html')

#Vue des Etats et recommandations
def recommendations_page(request):
    return render(request, 'home/recommandations.html')

#Web service pour afficher l'historique des mesures (50 dernières)
@api_view(['GET'])
def get_recent_data(request):
    limit = request.GET.get('limit', 50)
    data = SensorData.objects.select_related('fuel').all()[:int(limit)]
    result = [
        {
            'timestamp': d.timestamp.isoformat(),
            'pressure': d.pressure,
            'flow': d.flow,
            'temperature': d.temperature,
            'fuel_name': d.fuel.name
        }
        for d in data
    ]
    return Response(result)

@api_view(['GET'])
def get_kpi(request):
    """Calcule les KPI : moyennes, max, min des dernières 24h"""
    yesterday = timezone.now() - timedelta(hours=24)
    data = SensorData.objects.filter(timestamp__gte=yesterday)
    
    if data.count() == 0:
        return Response({
            'avg_pressure': 0,
            'avg_flow': 0,
            'avg_temperature': 0,
            'max_pressure': 0,
            'min_pressure': 0,
            'alert_count': 0
        })
    
    from statistics import mean
    
    # Calcul des moyennes et extrêmes
    pressures = [d.pressure for d in data]
    flows = [d.flow for d in data]
    temps = [d.temperature for d in data]
    
    # Compter les alertes en utilisant la méthode is_alert() (hors filtre)
    alert_count = 0
    for d in data:
        if d.is_alert():
            alert_count += 1
    
    result = {
        'avg_pressure': round(mean(pressures), 2),
        'avg_flow': round(mean(flows), 2),
        'avg_temperature': round(mean(temps), 2),
        'max_pressure': max(pressures),
        'min_pressure': min(pressures),
        'alert_count': alert_count
    }
    return Response(result)

@api_view(['GET'])
def get_top_alerts(request):
    """Top 10 des alertes les plus critiques (non résolues)"""
    limit = int(request.GET.get('limit', 10))
    alerts = Alert.objects.filter(resolved=False).order_by('-severity', '-created_at')[:limit]
    result = [
        {
            'type': a.alert_type,
            'severity': a.severity,
            'message': a.message,
            'recommendation': a.recommendation,
            'created_at': a.created_at.isoformat()
        }
        for a in alerts
    ]
    return Response(result)

@api_view(['GET'])
def get_fuels(request):
    """Liste des fuels avec leur état"""
    fuels = Fuel.objects.all()
    result = [
        {
            'id': f.id,
            'name': f.name,
            'status': f.status,
            'last_updated': f.last_updated.isoformat(),
            'current_pressure': f.current_pressure,
            'current_flow': f.current_flow,
            'current_temperature': f.current_temperature
        }
        for f in fuels
    ]
    return Response(result)

@api_view(['POST'])
def stop_fuel(request, fuel_id):
    """Arrêter un fuel spécifique"""
    try:
        fuel = Fuel.objects.get(id=fuel_id)
        fuel.status = 'ARRET'
        fuel.save()
        return Response({'status': 'success', 'message': f'{fuel.name} arrêté'})
    except Fuel.DoesNotExist:
        return Response({'status': 'error', 'message': 'Fuel non trouvé'}, status=404)

@api_view(['POST'])
def stop_all_fuels(request):
    """Arrêter tous les fuels (arrêt global de la simulation)"""
    Fuel.objects.all().update(status='ARRET')
    return Response({'status': 'success', 'message': 'Tous les fuels sont arrêtés'})

@api_view(['POST'])
def start_all_fuels(request):
    """Redémarrer tous les fuels"""
    Fuel.objects.all().update(status='ACTIF')
    return Response({'status': 'success', 'message': 'Tous les fuels sont redémarrés'})

@api_view(['GET'])
def export_fuels_csv(request):
    """Exporter les fuels en CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="fuels_export.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Nom', 'Statut', 'Dernière mise à jour', 'Pression', 'Débit', 'Température'])
    
    fuels = Fuel.objects.all()
    for fuel in fuels:
        writer.writerow([
            fuel.name, fuel.status, fuel.last_updated.strftime('%Y-%m-%d %H:%M:%S'),
            fuel.current_pressure, fuel.current_flow, fuel.current_temperature
        ])
    
    return response

@api_view(['GET'])
def get_recurring_alerts(request):
    """Alertes les plus récurrentes (top 5 par type)"""
    alerts = Alert.objects.filter(resolved=False).values('alert_type').annotate(
        count=Count('id')
    ).order_by('-count')[:5]
    
    return Response(list(alerts))

@api_view(['GET'])
def get_alert_recommendations(request):
    """Pour chaque type d'alerte, donner la recommandation standard"""
    recommendations = {
        'pressure_low': {
            'recommandation': 'Vérifier les pompes d\'alimentation et les fuites éventuelles.',
            'action_immediate': 'Augmenter la pression progressivement.',
            'prevention': 'Maintenance préventive des pompes tous les 3 mois.'
        },
        'pressure_high': {
            'recommandation': 'Réduire le débit immédiatement. Vérifier les vannes de régulation.',
            'action_immediate': 'Ouvrir la vanne de décharge.',
            'prevention': 'Installer un limiteur de pression automatique.'
        },
        'flow_low': {
            'recommandation': 'Vérifier les filtres et les obstructions dans le pipeline.',
            'action_immediate': 'Nettoyer les filtres en amont.',
            'prevention': 'Planifier le nettoyage des filtres chaque semaine.'
        },
        'flow_high': {
            'recommandation': 'Risque de surpression. Réduire le débit progressivement.',
            'action_immediate': 'Fermer partiellement la vanne de régulation.',
            'prevention': 'Calibrer les débitmètres mensuellement.'
        },
        'temp_low': {
            'recommandation': 'Vérifier les systèmes de chauffage du fuel.',
            'action_immediate': 'Activer les résistances de chauffage.',
            'prevention': 'Maintenance des systèmes thermiques.'
        },
        'temp_high': {
            'recommandation': 'Risque d\'évaporation excessive. Activer le refroidissement.',
            'action_immediate': 'Lancer le circuit de refroidissement.',
            'prevention': 'Installer des capteurs de température redondants.'
        }
    }
    return Response(recommendations)

@api_view(['GET'])
def get_system_resources(request):
    """Surveillance des ressources système (simulation)"""
    import random
    return Response({
        'cpu_usage': random.randint(30, 85),
        'memory_usage': random.randint(40, 75),
        'disk_usage': random.randint(35, 65),
        'network_status': 'stable',
        'active_connections': random.randint(5, 25),
        'uptime_seconds': random.randint(3600, 86400)
    })

# ... garder les vues existantes et ajouter :



@api_view(['GET'])
def get_fuels_list(request):
    """Liste tous les fuels avec leur état"""
    fuels = Fuel.objects.all()
    result = []
    for fuel in fuels:
        last_measure = fuel.measurements.first()
        result.append({
            'id': fuel.id,
            'name': fuel.name,
            'is_active': fuel.is_active,
            'last_pressure': last_measure.pressure if last_measure else None,
            'last_flow': last_measure.flow if last_measure else None,
            'last_temperature': last_measure.temperature if last_measure else None,
            'last_update': last_measure.timestamp.isoformat() if last_measure else None,
        })
    return Response(result)

@api_view(['POST'])
def toggle_fuel(request, fuel_id):
    """Activer/désactiver un fuel"""
    try:
        fuel = Fuel.objects.get(id=fuel_id)
        fuel.is_active = not fuel.is_active
        fuel.save()
        
        # Appeler le contrôleur du simulateur
        import requests
        action = 'start' if fuel.is_active else 'stop'
        requests.get(f'http://localhost:8080/{action}?fuel={fuel.name}', timeout=1)
        
        return Response({'status': 'success', 'is_active': fuel.is_active})
    except Fuel.DoesNotExist:
        return Response({'error': 'Fuel non trouvé'}, status=404)

@api_view(['GET'])
def export_fuels_csv(request):
    """Exporte toutes les données des fuels en CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="fuels_data.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Fuel', 'Timestamp', 'Pressure (bar)', 'Flow (m³/h)', 'Temperature (°C)', 'Alert Level'])
    
    data = SensorData.objects.select_related('fuel').all()[:1000]
    for d in data:
        writer.writerow([
            d.fuel.name,
            d.timestamp.isoformat(),
            d.pressure,
            d.flow,
            d.temperature,
            d.alert_level()
        ])
    
    return response

@api_view(['GET'])
def get_top_alerts(request):
    """Top 10 des alertes les plus critiques"""
    limit = int(request.GET.get('limit', 10))
    # Récupérer les mesures en alerte, triées par niveau de criticité
    alerts = SensorData.objects.select_related('fuel').all()[:200]
    alert_list = [d for d in alerts if d.is_alert()]
    alert_list.sort(key=lambda x: x.alert_level(), reverse=True)
    
    result = []
    for a in alert_list[:limit]:
        result.append({
            'fuel_name': a.fuel.name,
            'timestamp': a.timestamp.isoformat(),
            'pressure': a.pressure,
            'flow': a.flow,
            'temperature': a.temperature,
            'alert_level': a.alert_level(),
            'alert_reason': f"P:{a.pressure} bar / D:{a.flow} m³/h / T:{a.temperature}°C"
        })
    return Response(result)

@api_view(['GET'])
def get_recommendations(request):
    """Récupère les recommandations pour chaque type d'alerte"""
    recs = Alert.objects.all().order_by('-severity')
    return Response([
        {
            'alert_type': r.alert_type,
            'severity': r.severity,
            'title': r.title,
            'description': r.description,
            'recommended_action': r.recommended_action
        }
        for r in recs
    ])

@api_view(['GET'])
def get_stopped_fuels(request):
    """Liste des fuels arrêtés"""
    fuels = Fuel.objects.filter(is_active=False)
    return Response([{'name': f.name, 'stopped_at': f.created_at.isoformat()} for f in fuels])

@api_view(['GET'])
def get_system_resources(request):
    """Surveillance des ressources système"""
    import psutil
    return Response({
        'cpu_percent': psutil.cpu_percent(interval=1),
        'memory_percent': psutil.virtual_memory().percent,
        'disk_usage': psutil.disk_usage('/').percent,
        'active_fuels': Fuel.objects.filter(is_active=True).count(),
        'total_fuels': Fuel.objects.count(),
        'alerts_last_hour': SensorData.objects.filter(
            timestamp__gte=timezone.now() - timedelta(hours=1)
        ).count()
    })