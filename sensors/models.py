"""
Modèles de données pour l'application de monitoring de fuels.
"""
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


class UserProfile(models.Model):
    """
    Profil utilisateur (extension du modèle User de Django)
    """
    ROLE_CHOICES = [
        ('ADMIN', 'Administrateur'),
        ('OPERATOR', 'Opérateur'),
        ('VIEWER', 'Visiteur'),
        ('MAINTENANCE', 'Maintenance'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='VIEWER')
    can_control_fuels = models.BooleanField(default=False, help_text="Peut démarrer/arrêter les fuels")
    can_edit_recommendations = models.BooleanField(default=False, help_text="Peut modifier les recommandations")
    can_export_data = models.BooleanField(default=False, help_text="Peut exporter les données CSV")
    phone = models.CharField(max_length=20, blank=True)
    
    class Meta:
        verbose_name = "Profil utilisateur"
        verbose_name_plural = "Profils utilisateurs"
    
    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"


class Fuel(models.Model):
    """
    Représente un fuel unique (ex: Fuel A, Fuel B, etc.)
    """
    name = models.CharField(max_length=50, unique=True, help_text="Nom du fuel (ex: Fuel A - Gazoline)")
    is_active = models.BooleanField(default=True, help_text="True = simulation active, False = simulation arrêtée")
    created_at = models.DateTimeField(auto_now_add=True, help_text="Date de création")
    last_status_change = models.DateTimeField(null=True, blank=True)
    
    # Nouveaux fuels ajoutés
    fuel_type = models.CharField(max_length=50, default="Standard", help_text="Type de fuel")
    capacity = models.FloatField(default=1000, help_text="Capacité maximale en m³")
    current_stock = models.FloatField(default=650, help_text="Stock actuel en m³")
    
    class Meta:
        verbose_name = "Fuel"
        verbose_name_plural = "Fuels"
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({'ACTIF' if self.is_active else 'ARRÊTÉ'})"


class SensorData(models.Model):
    """
    Mesure d'un fuel spécifique (pression, débit, température)
    """
    fuel = models.ForeignKey(Fuel, on_delete=models.CASCADE, related_name='measurements', help_text="Fuel associé")
    pressure = models.FloatField(help_text="Pression en bar")
    flow = models.FloatField(help_text="Débit en m³/h")
    temperature = models.FloatField(help_text="Température en °C")
    timestamp = models.DateTimeField(auto_now_add=True, help_text="Horodatage de la mesure")
    
    # Nouvelles métriques
    vibration = models.FloatField(default=0, help_text="Vibration en mm/s")
    energy_consumption = models.FloatField(default=0, help_text="Consommation énergétique en kW")
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Donnée capteur"
        verbose_name_plural = "Données capteurs"
        indexes = [
            models.Index(fields=['fuel', '-timestamp']),
            models.Index(fields=['timestamp']),
        ]
    
    def is_alert(self) -> bool:
        """
        Détermine si cette mesure déclenche une alerte.
        Seuils critiques:
        - Pression: < 2.0 bar ou > 3.0 bar
        - Débit: < 100 m³/h ou > 140 m³/h
        - Température: < 42°C ou > 50°C
        """
        return (self.pressure < 2.0 or self.pressure > 3.0 or
                self.flow < 100 or self.flow > 140 or
                self.temperature < 42 or self.temperature > 50)
    
    def alert_level(self) -> int:
        """
        Calcule le niveau de criticité (0-3).
        """
        score = 0
        if self.pressure < 2.0 or self.pressure > 3.0:
            score += 1
        if self.flow < 100 or self.flow > 140:
            score += 1
        if self.temperature < 42 or self.temperature > 50:
            score += 1
        return score
    
    def get_alert_type(self) -> str:
        """Retourne le type d'alerte pour cette mesure"""
        if self.pressure < 2.0:
            return 'pressure_low'
        elif self.pressure > 3.0:
            return 'pressure_high'
        elif self.flow < 100:
            return 'flow_low'
        elif self.flow > 140:
            return 'flow_high'
        elif self.temperature < 42:
            return 'temperature_low'
        elif self.temperature > 50:
            return 'temperature_high'
        return 'normal'
    
    def __str__(self):
        return f"[{self.fuel.name}] {self.timestamp} - P:{self.pressure} F:{self.flow} T:{self.temperature}"


class Alert(models.Model):
    """
    Recommandation d'action pour un type d'alerte spécifique.
    """
    SEVERITY_CHOICES = [
        (1, 'Faible'),
        (2, 'Moyen'),
        (3, 'Critique'),
    ]
    
    alert_type = models.CharField(max_length=50, unique=True, help_text="Type d'alerte (ex: pressure_high, flow_low)")
    severity = models.IntegerField(choices=SEVERITY_CHOICES, default=1, help_text="Niveau de gravité")
    title = models.CharField(max_length=200, help_text="Titre de l'alerte")
    description = models.TextField(help_text="Description détaillée")
    recommended_action = models.TextField(help_text="Action recommandée pour corriger l'incident")
    created_at = models.DateTimeField(auto_now_add=True, help_text="Date de création")
    
    class Meta:
        verbose_name = "Recommandation d'alerte"
        verbose_name_plural = "Recommandations d'alertes"
        ordering = ['-severity', 'alert_type']
    
    def __str__(self):
        return f"{self.title} (Severité: {self.severity})"


class AccessLog(models.Model):
    """
    Journal des accès à l'application
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='access_logs')
    action = models.CharField(max_length=200)
    timestamp = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    class Meta:
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.user.username} - {self.action} - {self.timestamp}"