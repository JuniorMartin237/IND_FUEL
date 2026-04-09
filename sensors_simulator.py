import random
import time
import json
import threading
import websocket
from datetime import datetime

# Configuration des fuels
FUELS = [
    {"name": "Fuel A - Gazoline", "active": True, "sensors": {
        "pressure": {"value": 2.5, "min": 1.8, "max": 3.2, "step": 0.05},
        "flow": {"value": 120, "min": 90, "max": 150, "step": 2},
        "temperature": {"value": 45, "min": 38, "max": 52, "step": 0.5}
    }},
    {"name": "Fuel B - Diesel", "active": True, "sensors": {
        "pressure": {"value": 2.4, "min": 1.9, "max": 3.1, "step": 0.04},
        "flow": {"value": 115, "min": 95, "max": 145, "step": 1.8},
        "temperature": {"value": 46, "min": 40, "max": 51, "step": 0.4}
    }},
    {"name": "Fuel C - Kérosène", "active": True, "sensors": {
        "pressure": {"value": 2.6, "min": 2.0, "max": 3.0, "step": 0.03},
        "flow": {"value": 125, "min": 105, "max": 135, "step": 1.5},
        "temperature": {"value": 44, "min": 39, "max": 49, "step": 0.3}
    }},
    {"name": "Fuel D - Biofuel", "active": True, "sensors": {
        "pressure": {"value": 2.3, "min": 1.7, "max": 2.9, "step": 0.06},
        "flow": {"value": 110, "min": 85, "max": 140, "step": 2.2},
        "temperature": {"value": 47, "min": 41, "max": 53, "step": 0.6}
    }}
]

# État global des fuels (pour contrôle externe)
fuel_states = {fuel["name"]: fuel for fuel in FUELS}

def generate_data(fuel):
    """Génération d'une nouvelle valeur pour chaque capteur d'un fuel"""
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
    """Envoie les données d'un fuel spécifique"""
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
        print(f"⚠️ [{fuel_name}] Erreur: {e}")

def simulation_loop():
    """Boucle principale - envoie les données de tous les fuels actifs"""
    print("🚀 SIMULATEUR MULTI-FUEL DÉMARRÉ")
    print("⏱️  Envoi toutes les 2 secondes par fuel")
    print("-" * 50)
    
    while True:
        for fuel in FUELS:
            if fuel["active"]:
                send_fuel_data(fuel["name"])
        time.sleep(2)  # Cycle complet toutes les 2 secondes

def control_server():
    """Petit serveur HTTP pour contrôler l'état des fuels (arrêt/redémarrage)"""
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import urllib.parse
    
    class ControlHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == '/status':
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                status = {name: fuel["active"] for name, fuel in fuel_states.items()}
                self.wfile.write(json.dumps(status).encode())
            elif parsed.path.startswith('/stop'):
                fuel_name = urllib.parse.parse_qs(parsed.query).get('fuel', [None])[0]
                if fuel_name and fuel_name in fuel_states:
                    fuel_states[fuel_name]["active"] = False
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(f'Fuel "{fuel_name}" arrêté'.encode())
                else:
                    self.send_response(404)
                    self.end_headers()
            elif parsed.path.startswith('/start'):
                fuel_name = urllib.parse.parse_qs(parsed.query).get('fuel', [None])[0]
                if fuel_name and fuel_name in fuel_states:
                    fuel_states[fuel_name]["active"] = True
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(f'Fuel "{fuel_name}" redémarré'.encode())
                else:
                    self.send_response(404)
                    self.end_headers()
            else:
                self.send_response(404)
                self.end_headers()
        
        def log_message(self, format, *args):
            pass 
    
    server = HTTPServer(('localhost', 8080), ControlHandler)
    print("🎮 Serveur de contrôle démarré sur http://localhost:8080")
    print("   - GET /status : état des fuels")
    print("   - GET /stop?fuel=Nom : arrêter un fuel")
    print("   - GET /start?fuel=Nom : redémarrer un fuel")
    server.serve_forever()

if __name__ == "__main__":
    # Démarrage du serveur de contrôle dans un thread
    control_thread = threading.Thread(target=control_server, daemon=True)
    control_thread.start()
    
    # Démarrage de la simulation
    simulation_loop()