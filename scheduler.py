import logging
from apscheduler.schedulers.background import BackgroundScheduler
from storage import TaskStorage

logger = logging.getLogger("Scheduler")

class AgentScheduler:
    """Planificador de tareas periódicas / Cron interno."""
    def __init__(self, storage: TaskStorage):
        self.storage = storage
        self.scheduler = BackgroundScheduler()

    def _schedule_hourly_report(self):
        logger.info("⏰ Cron: Programando 'reporte_periodico'...")
        self.storage.enqueue_task(
            task_type="reporte_periodico",
            payload={"periodo": "1 hora", "tipo_analisis": "resumen_operativo"},
            priority=2
        )

    def _schedule_health_check(self):
        logger.info("⏰ Cron: Programando 'chequeo_salud'...")
        self.storage.enqueue_task(
            task_type="chequeo_salud",
            payload={"origen": "cron_interno"},
            priority=3
        )

    def start(self):
        # Tarea de chequeo de salud cada 15 minutos (para pruebas iniciales se puede ajustar)
        self.scheduler.add_job(
            self._schedule_health_check, 
            'interval', 
            minutes=15, 
            id='health_check_job',
            replace_existing=True
        )

        # Tarea de reporte de estado cada 1 hora
        self.scheduler.add_job(
            self._schedule_hourly_report, 
            'interval', 
            hours=1, 
            id='hourly_report_job',
            replace_existing=True
        )

        self.scheduler.start()
        logger.info("✅ Planificador de tareas recurrentes (APScheduler) iniciado.")

    def stop(self):
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("🛑 Planificador de tareas detenido.")
