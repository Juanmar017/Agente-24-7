import sys
import os
import json
import requests
from pathlib import Path

API_URL = os.getenv("AGENT_API_URL", "http://localhost:8000")

def print_help():
    print("""
======================================================
  Agente 24/7 - CLI para Proyectos en VS Code
======================================================
Uso:
  python code_cli.py audit <ruta_del_proyecto>   - Audita buenas practicas y dependencias
  python code_cli.py scan <ruta_del_proyecto>    - Escanea archivos y lenguajes del proyecto
  python code_cli.py status                      - Muestra el estado del agente y tokens usados
  python code_cli.py recent                      - Lista las ultimas tareas procesadas

Ejemplos:
  python code_cli.py audit .
  python code_cli.py audit C:\\MisProyectos\\MiApp
""")

def main():
    if len(sys.argv) < 2:
        print_help()
        return

    cmd = sys.argv[1].lower()

    try:
        if cmd == "status":
            resp = requests.get(f"{API_URL}/status", timeout=5)
            print("Estado del Agente 24/7:")
            print(json.dumps(resp.json(), indent=2))

        elif cmd == "recent":
            resp = requests.get(f"{API_URL}/tasks/recent", timeout=5)
            print("Ultimas tareas registradas:")
            for t in resp.json():
                print(f" - #{t['id']} [{t['task_type']}] Estado: {t['status']} (Prioridad: {t['priority']})")

        elif cmd in ["audit", "scan"]:
            target_path = sys.argv[2] if len(sys.argv) > 2 else "."
            abs_path = str(Path(target_path).resolve())

            task_type = "auditar_proyecto" if cmd == "audit" else "escanear_proyecto"
            print(f"[*] Enviando solicitud al Agente para {task_type} en: {abs_path}")

            resp = requests.post(f"{API_URL}/tasks", json={
                "task_type": task_type,
                "priority": 4,
                "payload": {"project_path": abs_path}
            }, timeout=5)

            if resp.status_code == 201:
                task_id = resp.json()["task_id"]
                print(f"[OK] Tarea encolada con ID #{task_id}. El agente la esta procesando...")
                print("Consulta el resultado en http://localhost:8000/tasks/recent o ejecuta: python code_cli.py recent")
            else:
                print(f"[!] Error al encolar tarea: {resp.text}")

        else:
            print(f"Comando desconocido: {cmd}")
            print_help()

    except requests.exceptions.ConnectionError:
        print(f"[!] No se pudo conectar con el agente en {API_URL}.")
        print("    Asegurate de haber iniciado el agente ejecutando: python main.py")

if __name__ == "__main__":
    main()
