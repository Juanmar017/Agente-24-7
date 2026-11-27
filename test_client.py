import time
import requests

API_URL = "http://localhost:8000"

def test_agent():
    print("1. Consultando estado inicial del agente...")
    try:
        resp = requests.get(f"{API_URL}/status")
        print("Métricas actuales:", resp.json())
    except requests.exceptions.ConnectionError:
        print("❌ Error: El agente no parece estar corriendo en http://localhost:8000. Inicia main.py primero.")
        return

    print("\n2. Enviando una tarea de análisis de datos con alta prioridad (prioridad 5)...")
    payload_tarea = {
        "task_type": "analisis_datos",
        "priority": 5,
        "payload": {
            "datos": [10.5, 23.1, 15.4, 99.2],
            "solicitante": "usuario_prueba"
        }
    }
    r = requests.post(f"{API_URL}/tasks", json=payload_tarea)
    print("Respuesta del servidor:", r.json())
    task_id = r.json().get("task_id")

    print("\n3. Enviando un Webhook externo (simulando Make / n8n / Stripe)...")
    payload_webhook = {
        "event": "usuario_registrado",
        "data": {"email": "cliente@ejemplo.com", "plan": "pro"},
        "priority": 3
    }
    r_wh = requests.post(f"{API_URL}/tasks/webhook", json=payload_webhook)
    print("Respuesta webhook:", r_wh.json())

    print("\n4. Esperando 3 segundos a que el worker procese las tareas...")
    time.sleep(3)

    print("\n5. Consultando tareas recientes...")
    r_recent = requests.get(f"{API_URL}/tasks/recent")
    for t in r_recent.json()[:5]:
        print(f" - ID #{t['id']} [{t['task_type']}] Status: {t['status']} (Prioridad: {t['priority']})")

    print("\n6. Métricas finales:")
    print(requests.get(f"{API_URL}/status").json())
    print("\n[OK] Prueba completada con exito!")

if __name__ == "__main__":
    test_agent()
