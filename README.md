<<<<<<< HEAD
# IND FUEL - Plateforme de Monitoring Multi-Fuel

## Objectif
Plateforme temps réel de supervision de pipelines multi-fuels avec:
- Simulation indépendante de 6 fuels (Gazoline, Diesel, Kérosène, Biofuel, Ethanol, Hydgrogène)
- Dashboard temps réel (webSocket)
- Stockage PostgreSQL
- Alertes critiques et recommandations
- Export CSV
- Contrôle à distance (arrêt/redémarrage par fuel)
- Gestion des utilisateurs avec habilitations et journal d'activités

## Stack Technique
BACKEND: Django 6.0, Django Channels, WebSocket
BASE DE DONNEES: PostgreSQL
FRONTEND: HTML5, CSS3, JavaScript, Chart.js, ApexCharts
SERVEUR ASGI: Uvicorn/daphne
SIMULATION: Python (threading, websocket-client)
MONITORING SYSTEME: psutil

## Installation Rapide

# 1. Cloner le projet
git clone https://github.com/JuniorMartin237/pipeline_fuel.git
cd pipeline_fuel

# 2. Créer environnement virtuel
python3 -m venv env #Linux/Mac
source env/bin/activate #Linux/Mac

python -m venv env #Windows
env\Scripts\activate #Windows

# 3. Intallation des dépendances depuis requirements.txt
pip install -r requirements.txt

# 4. Configuration de la base de données
CREATE USER ind_django WITH PASSWORD 'indfuel123';
CREATE DATABASE django_ind OWNER ind_django;
GRANT ALL PRIVILEGES ON DATABASE django_ind TO ind_django;

# 5. Migrations et données initiales
 python3 manage.py makemigrations
 python3 manage.py migrate
 python3 init_fuel.py
 python3 create_fuels.py
 python3 create_recommandations.py

Si vous êtes sur Windows c'est python et non python3

# 6. Lancer l'application

#TERMINAL 1 - Serveur Django
uvicorn ind_fuel.asgi:application --reload --port 8000
ou
daphne ind_fuel.asgi:application -b 127.0.0.1 -p 8000 (meilleur que uvicorn)

#TERMINAL 2 - Simulateur
python3 sensors_simulator.py

# AUTEUR
Junior Martin BAKETEG
Développeur full stack (Django & Flutter) & Data Analyste
6 ans d'expérience (4 ans en Dev Django/Flutter + 2 ans Data)

Projet réalisé en 1 mois
+237 695 694 369
juniorbaketegmartin@gmail.com
=======
# IND_FUEL
Pipeline multi-fuels : dashboard temps réel, capteurs virtuels (pression, débit, température), alertes &amp; recommandations. Multi-rôles, logs, exports CSV. Backend Django + WebSocket, front Flutter/HTML/CSS/JS. Industrie pétrole.
>>>>>>> 3bab63a70cbe7ede51b4d4ca8baa68a9a9393cc3
