from django.db import models

class Fuel(models.Model):
    """Représente un fuel unique (ex: Fuel A, Fuel B, etc.)"""
    name = models.CharField(max_length=50, unique=True)
    is_active = models.BooleanField(default=True)  # Simulation active ou arrêtée
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.name} ({'ACTIF' if self.is_active else 'ARRÊTÉ'})"

class SensorData(models.Model):
    """Mesure d'un fuel spécifique"""
    fuel = models.ForeignKey(Fuel, on_delete=models.CASCADE, related_name='measurements')
    pressure = models.FloatField()
    flow = models.FloatField()
    temperature = models.FloatField()
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
    
    def is_alert(self):
        """Détermine si cette mesure déclenche une alerte"""
        return (self.pressure < 2.0 or self.pressure > 3.0 or
                self.flow < 100 or self.flow > 140 or
                self.temperature < 42 or self.temperature > 50)
    
    def alert_level(self):
        """Niveau de criticité (1-3)"""
        score = 0
        if self.pressure < 2.0 or self.pressure > 3.0: score += 1
        if self.flow < 100 or self.flow > 140: score += 1
        if self.temperature < 42 or self.temperature > 50: score += 1
        return score  # 0 = normal, 1 = faible, 2 = moyen, 3 = critique
    
    def __str__(self):
        return f"[{self.fuel.name}] {self.timestamp} - P:{self.pressure} F:{self.flow} T:{self.temperature}"

class Alert(models.Model):
    """Recommandation d'action pour un type d'alerte"""
    alert_type = models.CharField(max_length=50, unique=True)  # pressure_high, pressure_low, flow_high, etc.
    severity = models.IntegerField(default=1)  # 1=faible, 2=moyen, 3=critique
    title = models.CharField(max_length=200)
    description = models.TextField()
    recommended_action = models.TextField()
    
    def __str__(self):
        return self.title