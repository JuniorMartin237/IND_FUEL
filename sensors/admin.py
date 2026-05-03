"""
Configuration de l'interface d'administration Django.
Permet de gérer facilement les fuels, les données capteurs et les alertes.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import Fuel, SensorData, Alert, UserProfile, AccessLog


class UserProfileInline(admin.StackedInline):
    """Afficher le profil utilisateur dans l'admin du User"""
    model = UserProfile
    can_delete = False


class CustomUserAdmin(UserAdmin):
    """User admin personnalisé avec le profil"""
    inlines = [UserProfileInline]
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'get_role')
    
    def get_role(self, obj):
        if hasattr(obj, 'profile'):
            return obj.profile.get_role_display()
        return '-'
    get_role.short_description = "Rôle"


# Ré-enregistrer le modèle User avec l'admin personnalisé
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


@admin.register(Fuel)
class FuelAdmin(admin.ModelAdmin):
    """Administration des fuels."""
    list_display = ('name', 'is_active', 'fuel_type', 'capacity', 'current_stock', 'created_at')
    list_filter = ('is_active', 'fuel_type')
    search_fields = ('name',)
    actions = ['activate_fuels', 'deactivate_fuels']
    
    def activate_fuels(self, request, queryset):
        queryset.update(is_active=True)
        self.message_user(request, f"{queryset.count()} fuel(s) activé(s)")
    activate_fuels.short_description = "Activer les fuels sélectionnés"
    
    def deactivate_fuels(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f"{queryset.count()} fuel(s) désactivé(s)")
    deactivate_fuels.short_description = "Désactiver les fuels sélectionnés"


@admin.register(SensorData)
class SensorDataAdmin(admin.ModelAdmin):
    """Administration des données capteurs."""
    list_display = ('fuel', 'pressure', 'flow', 'temperature', 'timestamp', 'is_alert_display')
    list_filter = ('fuel', 'timestamp')
    search_fields = ('fuel__name',)
    readonly_fields = ('timestamp',)
    
    def is_alert_display(self, obj):
        """Affichage visuel des alertes dans l'admin."""
        return "⚠️ ALERTE" if obj.is_alert() else "✓ OK"
    is_alert_display.boolean = True
    is_alert_display.short_description = "Alerte"


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    """Administration des recommandations d'alertes."""
    list_display = ('title', 'alert_type', 'severity', 'created_at')
    list_filter = ('severity', 'alert_type')
    search_fields = ('title', 'description')


@admin.register(AccessLog)
class AccessLogAdmin(admin.ModelAdmin):
    """Administration des journaux d'accès."""
    list_display = ('user', 'action', 'timestamp', 'ip_address')
    list_filter = ('action', 'timestamp')
    search_fields = ('user__username', 'action')
    readonly_fields = ('timestamp',)