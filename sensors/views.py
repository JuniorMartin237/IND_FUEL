"""
Vues Django pour l'application de monitoring de fuels.
"""
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count, Q
from django.http import HttpResponse
import csv
import random
import threading
import time

from .models import SensorData, Alert, Fuel, UserProfile, AccessLog


# ==================== UTILITAIRE : Créer un profil si inexistant ====================

def ensure_user_profile(user):
    """Crée un profil utilisateur si inexistant (admin inclus)"""
    try:
        profile = user.profile
    except UserProfile.DoesNotExist:
        # Déterminer le rôle : si superuser, on met ADMIN par défaut
        role = 'ADMIN' if user.is_superuser else 'VIEWER'
        profile = UserProfile.objects.create(
            user=user,
            role=role,
            can_control_fuels=(role == 'ADMIN'),
            can_export_data=(role == 'ADMIN')
        )
    return profile


def check_permission(user, required_role=None, can_control=False, can_export=False):
    """Vérifie les permissions d'un utilisateur (avec création auto du profil si besoin)"""
    if not user.is_authenticated:
        return False
    
    profile = ensure_user_profile(user)
    
    if profile.role == 'ADMIN':
        return True
    if required_role and profile.role != required_role:
        return False
    if can_control and not profile.can_control_fuels:
        return False
    if can_export and not profile.can_export_data:
        return False
    return True


# ==================== AUTHENTIFICATION ====================

def login_view(request):
    """Page de connexion"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    error = None
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            # S'assurer que l'utilisateur a un profil
            profile = ensure_user_profile(user)
            AccessLog.objects.create(
                user=user,
                action="Connexion",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            if profile.role == "ADMIN":
                return redirect('dashboard')
            else:
                return redirect('fuels_page')
        else:
            error = "Nom d'utilisateur ou mot de passe incorrect"
    
    return render(request, 'home/login.html', {'error': error})


def logout_view(request):
    """Déconnexion"""
    if request.user.is_authenticated:
        AccessLog.objects.create(
            user=request.user,
            action="Déconnexion",
            ip_address=request.META.get('REMOTE_ADDR')
        )
        logout(request)
    return redirect('login')


@login_required
def dashboard(request):
    """Page d'accueil avec tableau de bord"""
    if not check_permission(request.user):
        return redirect('login')
    return render(request, 'home/index.html')


@login_required
def fuels_page(request):
    """Page de surveillance détaillée des fuels"""
    if not check_permission(request.user):
        return redirect('login')
    return render(request, 'home/fuels.html')


@login_required
def recommendations_page(request):
    """Page des états, alertes et recommandations"""
    if not check_permission(request.user):
        return redirect('login')
    return render(request, 'home/recommandations.html')


@login_required
def users_page(request):
    """Page de gestion des utilisateurs (admin uniquement)"""
    if not check_permission(request.user, required_role='ADMIN'):
        return redirect('login')
    users = User.objects.all()
    return render(request, 'home/users.html', {'users': users})


@login_required
def logs_page(request):
    """Page de gestion des logs d'activités (admin uniquement)"""
    if not check_permission(request.user, required_role='ADMIN'):
        return redirect('login')
    return render(request, 'home/logAccess.html')


# ==================== API ENDPOINTS ====================


@api_view(['GET'])
@login_required
def get_recent_data(request):
    """Récupère l'historique des mesures avec alert_reason"""
    limit = request.GET.get('limit', 50)
    data = SensorData.objects.select_related('fuel').all()[:int(limit)]
    result = []
    for d in data:
        # Construction de l'alerte raison
        reasons = []
        if d.pressure < 2.0 or d.pressure > 3.0:
            reasons.append(f"Pression {d.pressure} bar")
        if d.flow < 100 or d.flow > 140:
            reasons.append(f"Débit {d.flow} m³/h")
        if d.temperature < 42 or d.temperature > 50:
            reasons.append(f"Température {d.temperature}°C")
        alert_reason = ", ".join(reasons) if reasons else "Normal"
        
        result.append({
            'timestamp': d.timestamp.isoformat(),
            'pressure': d.pressure,
            'flow': d.flow,
            'temperature': d.temperature,
            'fuel_name': d.fuel.name,
            'alert_type': d.get_alert_type(),
            'alert_level': d.alert_level(),
            'alert_reason': alert_reason 
        })
    return Response(result)


@api_view(['GET'])
@login_required
def get_kpi(request):
    """Calcule les KPI des dernières 24h"""
    yesterday = timezone.now() - timedelta(hours=24)
    data = SensorData.objects.filter(timestamp__gte=yesterday)
    
    if data.count() == 0:
        return Response({
            'avg_pressure': 0,
            'avg_flow': 0,
            'avg_temperature': 0,
            'max_pressure': 0,
            'min_pressure': 0,
            'alert_count': 0,
            'total_measurements': 0
        })
    
    from statistics import mean
    pressures = [d.pressure for d in data]
    flows = [d.flow for d in data]
    temps = [d.temperature for d in data]
    
    alert_count = sum(1 for d in data if d.is_alert())
    
    return Response({
        'avg_pressure': round(mean(pressures), 2),
        'avg_flow': round(mean(flows), 2),
        'avg_temperature': round(mean(temps), 2),
        'max_pressure': max(pressures),
        'min_pressure': min(pressures),
        'alert_count': alert_count,
        'total_measurements': data.count()
    })


@api_view(['GET'])
@login_required
def get_top_alerts(request):
    """Récupère les alertes avec leurs recommandations"""
    limit = int(request.GET.get('limit', 10))
    
    alerts = SensorData.objects.select_related('fuel').filter(
        Q(pressure__lt=2.0) | Q(pressure__gt=3.0) |
        Q(flow__lt=100) | Q(flow__gt=140) |
        Q(temperature__lt=42) | Q(temperature__gt=50)
    ).order_by('-timestamp')[:limit]
    
    recommendations = {r.alert_type: r for r in Alert.objects.all()}
    
    result = []
    for alert in alerts:
        alert_type = alert.get_alert_type()
        rec = recommendations.get(alert_type)
        
        result.append({
            'id': alert.id,
            'fuel_name': alert.fuel.name,
            'timestamp': alert.timestamp.isoformat(),
            'pressure': alert.pressure,
            'flow': alert.flow,
            'temperature': alert.temperature,
            'alert_level': alert.alert_level(),
            'alert_type': alert_type,
            'alert_reason': f"P:{alert.pressure} bar / D:{alert.flow} m³/h / T:{alert.temperature}°C",
            'recommendation': {
                'title': rec.title if rec else "Alerte critique",
                'description': rec.description if rec else "Vérifier immédiatement les paramètres du fuel",
                'recommended_action': rec.recommended_action if rec else "Couper le fuel et contacter la maintenance"
            } if rec else None
        })
    
    return Response(result)


@api_view(['GET'])
@login_required
def get_fuels(request):
    """Liste tous les fuels avec leur état"""
    fuels = Fuel.objects.all()
    result = []
    for fuel in fuels:
        last_measure = fuel.measurements.first()
        result.append({
            'id': fuel.id,
            'name': fuel.name,
            'is_active': fuel.is_active,
            'fuel_type': fuel.fuel_type,
            'capacity': fuel.capacity,
            'current_stock': fuel.current_stock,
            'last_pressure': last_measure.pressure if last_measure and fuel.is_active else None,
            'last_flow': last_measure.flow if last_measure and fuel.is_active else None,
            'last_temperature': last_measure.temperature if last_measure and fuel.is_active else None,
            'last_vibration': last_measure.vibration if last_measure and fuel.is_active else None,
            'last_energy': last_measure.energy_consumption if last_measure and fuel.is_active else None,
            'last_update': last_measure.timestamp.isoformat() if last_measure and fuel.is_active else None,
            'alert_level': last_measure.alert_level() if last_measure and fuel.is_active else 0,
            'alert_type': last_measure.get_alert_type() if last_measure and fuel.is_active else 'normal'
        })
    return Response(result)


@api_view(['POST'])
@login_required
def toggle_fuel(request, fuel_id):
    """Active ou désactive un fuel avec délai"""
    if not check_permission(request.user, can_control=True):
        return Response({'error': 'Permission non accordée'}, status=403)
    
    try:
        fuel = Fuel.objects.get(id=fuel_id)
        new_status = not fuel.is_active
        
        # Lancement asynchrone du changement avec délai
        change_fuel_status_async(fuel_id, new_status)
        
        AccessLog.objects.create(
            user=request.user,
            action=f"Demande de {'démarrage' if new_status else 'arrêt'} du fuel {fuel.name}",
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        return Response({
            'status': 'pending',
            'is_active': fuel.is_active,
            'message': f"{'Démarrage' if new_status else 'Arrêt'} en cours (quelques secondes)"
        })
    except Fuel.DoesNotExist:
        return Response({'error': 'Fuel non trouvé'}, status=404)


@api_view(['GET'])
@login_required
def export_fuels_csv(request):
    """Exporte toutes les données des fuels en CSV"""
    if not check_permission(request.user, can_export=True):
        return Response({'error': 'Permission non accordée'}, status=403)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="fuels_data.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Fuel', 'Timestamp', 'Pressure (bar)', 'Flow (m³/h)', 'Temperature (°C)', 'Alert Level', 'Alert Type'])
    
    data = SensorData.objects.select_related('fuel').all()[:5000]
    for d in data:
        writer.writerow([
            d.fuel.name,
            d.timestamp.isoformat(),
            d.pressure,
            d.flow,
            d.temperature,
            d.alert_level(),
            d.get_alert_type()
        ])
    
    AccessLog.objects.create(
        user=request.user,
        action="Export CSV des données",
        ip_address=request.META.get('REMOTE_ADDR')
    )
    
    return response


@api_view(['GET'])
@login_required
def get_alert_recommendations(request):
    """Récupère toutes les recommandations d'actions"""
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
@login_required
def get_stopped_fuels(request):
    """Liste des fuels actuellement arrêtés"""
    fuels = Fuel.objects.filter(is_active=False)
    return Response([
        {
            'id': f.id,
            'name': f.name, 
            'stopped_at': f.created_at.isoformat(),
            'fuel_type': f.fuel_type
        } 
        for f in fuels
    ])


@api_view(['GET'])
@login_required
def get_fuel_detail(request, fuel_id):
    """Récupère les détails complets d'un fuel pour le modal"""
    try:
        fuel = Fuel.objects.get(id=fuel_id)
        last_measure = fuel.measurements.first()
        history = list(fuel.measurements.all()[:20])
        
        return Response({
            'id': fuel.id,
            'name': fuel.name,
            'is_active': fuel.is_active,
            'fuel_type': fuel.fuel_type,
            'capacity': fuel.capacity,
            'current_stock': fuel.current_stock,
            'stock_percentage': (fuel.current_stock / fuel.capacity) * 100 if fuel.capacity > 0 else 0,
            'last_pressure': last_measure.pressure if last_measure else None,
            'last_flow': last_measure.flow if last_measure else None,
            'last_temperature': last_measure.temperature if last_measure else None,
            'last_update': last_measure.timestamp.isoformat() if last_measure else None,
            'alert_level': last_measure.alert_level() if last_measure else 0,
            'alert_type': last_measure.get_alert_type() if last_measure else 'normal',
            'history': [
                {
                    'timestamp': m.timestamp.isoformat(),
                    'pressure': m.pressure,
                    'flow': m.flow,
                    'temperature': m.temperature
                }
                for m in history
            ]
        })
    except Fuel.DoesNotExist:
        return Response({'error': 'Fuel non trouvé'}, status=404)


@api_view(['GET'])
@login_required
def get_system_resources(request):
    """Surveillance des ressources système"""
    try:
        import psutil
        return Response({
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_usage': psutil.disk_usage('/').percent,
            'active_fuels': Fuel.objects.filter(is_active=True).count(),
            'total_fuels': Fuel.objects.count(),
            'alerts_last_hour': SensorData.objects.filter(
                timestamp__gte=timezone.now() - timedelta(hours=1)
            ).filter(
                Q(pressure__lt=2.0) | Q(pressure__gt=3.0) |
                Q(flow__lt=100) | Q(flow__gt=140) |
                Q(temperature__lt=42) | Q(temperature__gt=50)
            ).count(),
            'cpu_freq': psutil.cpu_freq().current if psutil.cpu_freq() else 0,
            'cpu_cores': psutil.cpu_count(),
            'memory_total': psutil.virtual_memory().total // (1024**2),
            'memory_used': psutil.virtual_memory().used // (1024**2),
            'disk_total': psutil.disk_usage('/').total // (1024**3),
            'disk_used': psutil.disk_usage('/').used // (1024**3),
        })
    except ImportError:
        return Response({
            'cpu_percent': random.randint(30, 85),
            'memory_percent': random.randint(40, 75),
            'disk_usage': random.randint(35, 65),
            'active_fuels': Fuel.objects.filter(is_active=True).count(),
            'total_fuels': Fuel.objects.count(),
            'alerts_last_hour': random.randint(0, 15),
            'cpu_freq': 2400,
            'cpu_cores': 8,
            'memory_total': 16384,
            'memory_used': random.randint(4096, 12288),
            'disk_total': 512,
            'disk_used': random.randint(100, 300),
        })


# ==================== GESTION DES UTILISATEURS (Admin uniquement) ====================

@api_view(['GET'])
@login_required
def get_all_users(request):
    """Récupérer tous les utilisateurs"""
    if not check_permission(request.user, required_role='ADMIN'):
        return Response({'error': 'Permission non accordée'}, status=403)
    
    users = User.objects.all().exclude(id=request.user.id)
    result = []
    for u in users:
        profile = ensure_user_profile(u)
        result.append({
            'id': u.id,
            'username': u.username,
            'email': u.email,
            'role': profile.role,
            'can_control_fuels': profile.can_control_fuels,
            'can_export_data': profile.can_export_data,
            'is_active': u.is_active,
            'last_login': u.last_login.isoformat() if u.last_login else None
        })
    return Response(result)


@api_view(['POST'])
@login_required
def create_user(request):
    """Créer un nouvel utilisateur"""
    if not check_permission(request.user, required_role='ADMIN'):
        return Response({'error': 'Permission non accordée'}, status=403)
    
    try:
        username = request.data.get('username')
        email = request.data.get('email')
        password = request.data.get('password')
        role = request.data.get('role', 'VIEWER')
        can_control_fuels = request.data.get('can_control_fuels', False)
        can_export_data = request.data.get('can_export_data', False)
        
        if not username or not password:
            return Response({'error': 'Nom d\'utilisateur et mot de passe requis'}, status=400)
        
        if User.objects.filter(username=username).exists():
            return Response({'error': 'Nom d\'utilisateur déjà existant'}, status=400)
        
        if email and User.objects.filter(email=email).exists():
            return Response({'error': 'Email déjà utilisé'}, status=400)
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )
        
        UserProfile.objects.create(
            user=user,
            role=role,
            can_control_fuels=can_control_fuels,
            can_export_data=can_export_data
        )
        
        AccessLog.objects.create(
            user=request.user,
            action=f"Création de l'utilisateur {username}",
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        return Response({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': role,
            'can_control_fuels': can_control_fuels,
            'can_export_data': can_export_data,
            'is_active': user.is_active
        }, status=201)
    except Exception as e:
        return Response({'error': str(e)}, status=400)


@api_view(['PUT'])
@login_required
def update_user(request, user_id):
    """Modifier un utilisateur existant"""
    if not check_permission(request.user, required_role='ADMIN'):
        return Response({'error': 'Permission non accordée'}, status=403)
    
    try:
        user = User.objects.get(id=user_id)
        profile = ensure_user_profile(user)
        
        if user.id == request.user.id:
            return Response({'error': 'Vous ne pouvez pas modifier votre propre compte via cette interface'}, status=400)
        
        if 'role' in request.data:
            profile.role = request.data['role']
        if 'can_control_fuels' in request.data:
            profile.can_control_fuels = request.data['can_control_fuels']
        if 'can_export_data' in request.data:
            profile.can_export_data = request.data['can_export_data']
        if 'email' in request.data and request.data['email']:
            user.email = request.data['email']
        if 'password' in request.data and request.data['password']:
            user.set_password(request.data['password'])
        
        profile.save()
        user.save()
        
        AccessLog.objects.create(
            user=request.user,
            action=f"Modification de l'utilisateur {user.username}",
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        return Response({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': profile.role,
            'can_control_fuels': profile.can_control_fuels,
            'can_export_data': profile.can_export_data,
            'is_active': user.is_active
        })
    except User.DoesNotExist:
        return Response({'error': 'Utilisateur non trouvé'}, status=404)
    except Exception as e:
        return Response({'error': str(e)}, status=400)


@api_view(['POST'])
@login_required
def toggle_user_active(request, user_id):
    """Activer ou désactiver un utilisateur"""
    if not check_permission(request.user, required_role='ADMIN'):
        return Response({'error': 'Permission non accordée'}, status=403)
    
    try:
        user = User.objects.get(id=user_id)
        
        if user.id == request.user.id:
            return Response({'error': 'Vous ne pouvez pas désactiver votre propre compte'}, status=400)
        
        user.is_active = not user.is_active
        user.save()
        
        action = "activation" if user.is_active else "désactivation"
        AccessLog.objects.create(
            user=request.user,
            action=f"{action} de l'utilisateur {user.username}",
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        return Response({
            'id': user.id,
            'username': user.username,
            'is_active': user.is_active
        })
    except User.DoesNotExist:
        return Response({'error': 'Utilisateur non trouvé'}, status=404)


# ==================== GESTION DES LOGS ====================

@api_view(['GET'])
@login_required
def get_activity_logs(request):
    """Récupérer les logs d'activités (filtrable par utilisateur, action, date)"""
    if not check_permission(request.user, required_role='ADMIN'):
        return Response({'error': 'Permission non accordée'}, status=403)
    
    logs = AccessLog.objects.all()
    
    user_id = request.GET.get('user_id')
    action = request.GET.get('action')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    limit = int(request.GET.get('limit', 100))
    
    if user_id and user_id.isdigit():
        logs = logs.filter(user_id=int(user_id))
    if action:
        logs = logs.filter(action__icontains=action)
    if start_date:
        logs = logs.filter(timestamp__gte=start_date)
    if end_date:
        logs = logs.filter(timestamp__lte=end_date)
    
    logs = logs[:limit]
    
    result = []
    for log in logs:
        profile = ensure_user_profile(log.user)
        result.append({
            'id': log.id,
            'username': log.user.username,
            'user_role': profile.role,
            'action': log.action,
            'timestamp': log.timestamp.isoformat(),
            'ip_address': log.ip_address
        })
    
    return Response(result)


@api_view(['GET'])
@login_required
def export_logs_csv(request):
    """Exporter les logs d'activités en CSV"""
    if not check_permission(request.user, required_role='ADMIN'):
        return Response({'error': 'Permission non accordée'}, status=403)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="activity_logs.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'Utilisateur', 'Rôle', 'Action', 'Date/Heure', 'Adresse IP'])
    
    logs = AccessLog.objects.all().order_by('-timestamp')
    for log in logs:
        profile = ensure_user_profile(log.user)
        writer.writerow([
            log.id,
            log.user.username,
            profile.role,
            log.action,
            log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            log.ip_address or ''
        ])
    
    return response


@api_view(['GET'])
@login_required
def get_logs_stats(request):
    """Récupérer les statistiques des logs"""
    if not check_permission(request.user, required_role='ADMIN'):
        return Response({'error': 'Permission non accordée'}, status=403)
    
    total_logs = AccessLog.objects.count()
    logs_by_action = dict(AccessLog.objects.values('action').annotate(count=Count('id')))
    logs_by_user = []
    
    for log_user in User.objects.all():
        count = AccessLog.objects.filter(user=log_user).count()
        if count > 0:
            profile = ensure_user_profile(log_user)
            logs_by_user.append({
                'username': log_user.username,
                'count': count,
                'role': profile.role
            })
    
    logs_by_user.sort(key=lambda x: x['count'], reverse=True)
    
    return Response({
        'total_logs': total_logs,
        'logs_by_action': logs_by_action,
        'logs_by_user': logs_by_user[:10],
        'last_24h': AccessLog.objects.filter(timestamp__gte=timezone.now() - timedelta(hours=24)).count()
    })


def change_fuel_status_async(fuel_id, new_status):
    """Change le statut d'un fuel avec délai (exécution asynchrone)"""
    def delayed_action():
        # Délai selon l'action
        if new_status:  # Démarrage
            time.sleep(22)  # 20-25 secondes
        else:  # Arrêt
            time.sleep(12)  # 10-15 secondes
        
        try:
            fuel = Fuel.objects.get(id=fuel_id)
            fuel.is_active = new_status
            fuel.last_status_change = timezone.now()
            fuel.save()
            
            # Appel au simulateur externe
            import requests
            action = 'start' if new_status else 'stop'
            try:
                requests.get(f'http://localhost:8080/{action}?fuel={fuel.name}', timeout=2)
            except:
                pass
        except Exception as e:
            print(f"Erreur lors du changement de statut: {e}")
    
    thread = threading.Thread(target=delayed_action)
    thread.daemon = True
    thread.start()