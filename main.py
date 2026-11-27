import threading
import logging
import uvicorn
import config
from storage import TaskStorage
from scheduler import AgentScheduler
from agent_worker import AutonomousWorker
from api import app

# Configuración del Logger principal
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s"
)
logger = logging.getLogger("Main")

def main():
    logger.info("==================================================")
    logger.info("   INICIANDO SISTEMA DE AGENTE AUTÓNOMO 24/7     ")
    logger.info("==================================================")

    # 1. Inicializar almacenamiento
    storage = TaskStorage()

    # 2. Iniciar el planificador de tareas periódicas (Cron)
    scheduler = AgentScheduler(storage)
    scheduler.start()

    # 3. Iniciar el Worker en un hilo dedicado en segundo plano
    worker = AutonomousWorker(storage)
    worker_thread = threading.Thread(target=worker.run_loop, daemon=True, name="WorkerThread")
    worker_thread.start()

    logger.info(f"🌐 Servidor Webhook / API escuchando en: http://{config.HOST}:{config.PORT}")
    logger.info(f"📖 Documentación interactiva Swagger: http://localhost:{config.PORT}/docs")
    logger.info("💡 Para detener el agente presione Ctrl + C")

    try:
        # 4. Iniciar el servidor web (FastAPI / Uvicorn)
        uvicorn.run(app, host=config.HOST, port=config.PORT, log_level="warning")
    except (KeyboardInterrupt, SystemExit):
        logger.info("🛑 Señal de apagado recibida.")
    finally:
        scheduler.stop()
        worker.stop()
        logger.info("👋 Sistema de agente 24/7 detenido limpiamente.")

if __name__ == "__main__":
    main()
