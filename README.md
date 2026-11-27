# Agente Autónomo 24/7 (Worker + Webhooks + Cron)

Sistema de ejecución continua para tareas de análisis, monitoreo y procesamiento de eventos, diseñado para correr 24/7 de forma confiable, con tolerancia a fallos, persistencia en SQLite y control de costos.

---

## 🏗️ Arquitectura y Componentes

1. **Planificador Recurrente (Cron Interno)**: Basado en `APScheduler`, genera tareas periódicas automáticas (ej. chequeos de salud cada 15 min, reportes cada hora).
2. **Receptor Webhook / API HTTP**: Basado en `FastAPI` + `Uvicorn`, escucha en el puerto `8000` para recibir eventos en tiempo real desde Make, n8n, Zapier, scripts de Python o webhooks externos.
3. **Persistencia & Cola de Tareas (`tasks.db`)**: Base de datos SQLite optimizada con modo `WAL` (*Write-Ahead Logging*) que permite lectura y escritura concurrente sin bloqueos.
4. **Worker Autónomo**: Bucle de trabajo continuo con:
   - Procesamiento según prioridad.
   - **Circuit Breaker**: Bloqueo de seguridad si se alcanza el límite de tokens diario.
   - **Tolerancia a fallos**: Reintentos automáticos configurables con marcado de error.

---

## 🚀 Puesta en Marcha Rápida

### Opción A: Ejecución Local en Windows (Recomendado para desarrollo)

1. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Iniciar el agente unificado**:
   ```bash
   python main.py
   ```
   Verás en consola:
   - El Worker listo y escuchando la cola.
   - El planificador APScheduler activo.
   - El servidor API levantado en `http://localhost:8000`.

3. **Ver la documentación Swagger**:
   Abre tu navegador en: [http://localhost:8000/docs](http://localhost:8000/docs).

4. **Probar el flujo con el cliente de prueba**:
   En otra terminal ejecuta:
   ```bash
   python test_client.py
   ```

---

### Opción B: Ejecución Continua 24/7 en Servidor / VPS con Docker

Si tienes Docker instalado:

```bash
docker-compose up -d --build
```

El parámetro `restart: unless-stopped` asegura que si el contenedor o el servidor se reinician, el agente arrancará automáticamente.

---

## 📡 Endpoints Disponibles

- `POST /tasks`: Encola una tarea personalizada con prioridad (1 a 10).
- `POST /tasks/webhook`: Endpoint simplificado para integrar con servicios externos (n8n, Make, Stripe, etc.).
- `GET /status`: Muestra las métricas actuales del agente (tareas pendientes, completadas, tokens consumidos hoy).
- `GET /tasks/recent`: Lista el historial de las últimas tareas procesadas.

---

## 💻 Uso directo en Visual Studio Code para tus Proyectos

El proyecto incluye la carpeta `.vscode/` preconfigurada con:
- `launch.json`: Presiona **F5** en VS Code para iniciar el agente con el depurador de Python.
- `tasks.json`: Ejecuta el agente o lanza auditorías desde `Terminal > Run Task...`.
- `code_cli.py`: Herramienta CLI para enviar cualquier proyecto al agente desde el terminal integrado:

```bash
# Auditar el proyecto actual o cualquier carpeta externa
python code_cli.py audit "C:\Ruta\A\Tu\Proyecto"

# Escanear archivos y lenguajes
python code_cli.py scan "C:\Ruta\A\Tu\Proyecto"

# Ver estado del agente
python code_cli.py status
```

