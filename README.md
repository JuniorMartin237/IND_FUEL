# IND FUEL - Supervision temps réel

# Requise
Activer l'environnement virtuel
1. Accéder au repertoire
2. Activation enivronnement; `source env/bin/activate` (si vous utilisez une distribution Linux)
3. Démarrer PostgreSQL
4. Créer la base données `django_ind`
5. Dans votre projet, effectuer les migrations

## Lancer le projet
1. Terminal 1 : `uvicorn ind_fuel.asgi:application --reload --port 8000`
2. Terminal 2 : `python sensors_simulator.py`
3. Navigateur : http://127.0.0.1:8000

## Technologies
- Django
- Channels (WebSocket)
- Django rest framework (création des web services/api)
- psutil (gestion des ressources système)
- Chart.js (graphique temps réel)
- Simulateur Python (capteurs pression, débit, température) de 4 pipelines

## Fonctionnalités

## Page Dashboard
- Affichage temps réel des 3 capteurs 
- Alertes visuelles si seuils dépassés par pipeline
- Historique graphique des 50 dernières mesures
 
## Page Surveillance de Fuels (Pipeline)
- Affiche de chaque état en temps réel de chaque pipeline:
    - Affiche des capteurs
    - Affiche de date de mise à jour
    - Alerte critique pour consulter l'alerte et voir l'action à mener
    - Arrêt/Démarrage du pipeline
- Gestion manuelle des pipeline (arrêt, redémarrage, export de données)

## Page Etat & Recommandation
- Affiche des recommandations 
- Afiiche des critiques recurrentes des pipelines
- Monitroirng des ressources système
