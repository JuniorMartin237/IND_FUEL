"""
Simulateur de capteurs pour le monitoring de fuels multi‑canaux.
- Génère des données aléatoires mais réalistes (pression, débit, température)
- Envoie les données à Django via WebSocket (ws://localhost:8000/ws/sensors/)
- Fournit un serveur HTTP de contrôle (port 8080) pour activer/désactiver un fuel
- Exécute le serveur de contrôle dans un thread, puis lance la boucle de simulation
"""

import random
import time
import json
import threading
import websocket
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse

# ----------------------------------------------------------------------
# Configuration des 6 fuels avec leurs plages de fonctionnement
# Chaque fuel a des caractéristiques propres (min/max/step)
# ----------------------------------------------------------------------
FUELS = [
    {
        "name": "Fuel A - Gazoline",
        "active": True,
        "sensors": {
            "pressure":   {"value": 2.5, "min": 1.8, "max": 3.2, "step": 0.05},
            "flow":       {"value": 120, "min": 90,  "max": 150, "step": 2},
            "temperature": {"value": 45, "min": 38,  "max": 52,  "step": 0.5}
        }
    },
    {
        "name": "Fuel B - Diesel",
        "active": True,
        "sensors": {
            "pressure":   {"value": 2.4, "min": 1.9, "max": 3.1, "step": 0.04},
            "flow":       {"value": 115, "min": 95,  "max": 145, "step": 1.8},
            "temperature": {"value": 46, "min": 40,  "max": 51,  "step": 0.4}
        }
    },
    {
        "name": "Fuel C - Kérosène",
        "active": True,
        "sensors": {
            "pressure":   {"value": 2.6, "min": 2.0, "max": 3.0, "step": 0.03},
            "flow":       {"value": 125, "min": 105, "max": 135, "step": 1.5},
            "temperature": {"value": 44, "min": 39,  "max": 49,  "step": 0.3}
        }
    },
    {
        "name": "Fuel D - Biofuel",
        "active": True,
        "sensors": {
            "pressure":   {"value": 2.3, "min": 1.7, "max": 2.9, "step": 0.06},
            "flow":       {"value": 110, "min": 85,  "max": 140, "step": 2.2},
            "temperature": {"value": 47, "min": 41,  "max": 53,  "step": 0.6}
        }
    },
    # ==================== NOUVEAUX FUELS ====================
    {
        "name": "Fuel E - Ethanol",
        "active": True,
        "sensors": {
            "pressure":   {"value": 2.2, "min": 1.6, "max": 2.8, "step": 0.04},
            "flow":       {"value": 105, "min": 80,  "max": 130, "step": 1.8},
            "temperature": {"value": 48, "min": 42,  "max": 54,  "step": 0.5}
        }
    },
    {
        "name": "Fuel F - Hydrogène",
        "active": True,
        "sensors": {
            "pressure":   {"value": 2.8, "min": 2.2, "max": 3.5, "step": 0.06},
            "flow":       {"value": 130, "min": 110, "max": 160, "step": 2.2},
            "temperature": {"value": 42, "min": 36,  "max": 48,  "step": 0.4}
        }
    }
]

# État global modifiable par le serveur de contrôle
fuel_states = {fuel["name"]: fuel for fuel in FUELS}

# Noms des fuels pour référence
FUEL_NAMES = [fuel["name"] for fuel in FUELS]


def generate_data(fuel):
    """
    Génère une nouvelle valeur pour chaque capteur du fuel.
    Utilise une marche aléatoire bornée par min/max.
    """
    sensors = fuel["sensors"]
    data = {}
    for name, cfg in sensors.items():
        delta = random.uniform(-cfg["step"], cfg["step"])
        new_val = cfg["value"] + delta
        new_val = max(cfg["min"], min(cfg["max"], new_val))
        cfg["value"] = new_val
        data[name] = round(new_val, 2)
    return data


def send_fuel_data(fuel_name):
    """
    Envoie une mesure du fuel via WebSocket au serveur Django.
    Si le fuel est désactivé ou injoignable, on ignore simplement.
    """
    fuel = fuel_states.get(fuel_name)
    if not fuel or not fuel["active"]:
        return

    data = generate_data(fuel)
    payload = {
        "fuel_name": fuel_name,
        "pressure": data["pressure"],
        "flow": data["flow"],
        "temperature": data["temperature"],
        "timestamp": datetime.now().isoformat()
    }

    try:
        ws = websocket.WebSocket()
        ws.connect("ws://localhost:8000/ws/sensors/", timeout=1)
        ws.send(json.dumps(payload))
        ws.close()
        print(f"📡 [{fuel_name}] Envoyé : {data}")
    except Exception as e:
        # Le serveur Django n'est peut-être pas encore prêt
        print(f"⚠️ [{fuel_name}] Erreur WebSocket: {e}")


def simulation_loop():
    """
    Boucle infinie qui envoie les données de tous les fuels actifs.
    Cycle complet toutes les 2 secondes (un fuel après l'autre).
    """
    print("🚀 SIMULATEUR MULTI-FUEL DÉMARRÉ (6 fuels)")
    print("⏱️  Envoi toutes les 2 secondes par fuel")
    print("-" * 50)
    print("Fuels configurés:")
    for fuel in FUELS:
        print(f"   - {fuel['name']}")
    print("-" * 50)

    while True:
        for fuel in FUELS:
            if fuel["active"]:
                send_fuel_data(fuel["name"])
        time.sleep(2)


def control_server():
    """
    Mini serveur HTTP (port 8080) pour contrôler les fuels à distance.
    Endpoints:
        GET /status               → état (actif/inactif) de tous les fuels
        GET /stop?fuel=Nom        → arrête un fuel
        GET /start?fuel=Nom       → redémarre un fuel
        GET /fuels/list           → liste de tous les fuels
    """
    class ControlHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            
            if parsed.path == '/status':
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                status = {name: fuel["active"] for name, fuel in fuel_states.items()}
                self.wfile.write(json.dumps(status).encode())
            
            elif parsed.path == '/fuels/list':
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                fuels_list = [{"name": name, "active": fuel["active"]} for name, fuel in fuel_states.items()]
                self.wfile.write(json.dumps(fuels_list).encode())

            elif parsed.path.startswith('/stop'):
                qs = urllib.parse.parse_qs(parsed.query)
                fuel_name = qs.get('fuel', [None])[0]
                if fuel_name and fuel_name in fuel_states:
                    fuel_states[fuel_name]["active"] = False
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(f'Fuel "{fuel_name}" arrêté'.encode())
                else:
                    self.send_response(404)
                    self.end_headers()
                    self.wfile.write(f'Fuel "{fuel_name}" non trouvé'.encode())

            elif parsed.path.startswith('/start'):
                qs = urllib.parse.parse_qs(parsed.query)
                fuel_name = qs.get('fuel', [None])[0]
                if fuel_name and fuel_name in fuel_states:
                    fuel_states[fuel_name]["active"] = True
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(f'Fuel "{fuel_name}" redémarré'.encode())
                else:
                    self.send_response(404)
                    self.end_headers()
                    self.wfile.write(f'Fuel "{fuel_name}" non trouvé'.encode())
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, format, *args):
            # Rendre silencieux pour ne pas polluer la console
            pass

    server = HTTPServer(('localhost', 8080), ControlHandler)
    print("🎮 Serveur de contrôle démarré sur http://localhost:8080")
    print("   - GET /status")
    print("   - GET /fuels/list")
    print("   - GET /stop?fuel=Nom")
    print("   - GET /start?fuel=Nom")
    server.serve_forever()


if __name__ == "__main__":
    print("=" * 60)
    print("         SIMULATEUR MULTI-FUEL IND FUEL")
    print("=" * 60)
    print(f"Version: 2.0 - {len(FUELS)} fuels configurés")
    print("=" * 60)
    
    # Le serveur HTTP de contrôle tourne dans un thread séparé
    control_thread = threading.Thread(target=control_server, daemon=True)
    control_thread.start()
    
    # Attendre un peu que le serveur WebSocket soit prêt
    time.sleep(1)
    
    # Boucle principale de simulation
    simulation_loop()