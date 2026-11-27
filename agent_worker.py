import time
import logging
from datetime import datetime, timezone
from typing import Dict, Any
import config
from storage import TaskStorage
from tools.code_manager import CodeProjectManager

logger = logging.getLogger("Worker")

class AutonomousWorker:
    def __init__(self, storage: TaskStorage):
        self.storage = storage
        self.running = False

    def check_circuit_breaker(self) -> bool:
        """Verifica si el uso diario de tokens supera el presupuesto."""
        tokens_today = self.storage.get_tokens_today()
        if tokens_today >= config.DAILY_TOKEN_BUDGET:
            logger.warning(
                f"🚨 CIRCUIT BREAKER ACTIVO: Límite de tokens alcanzado "
                f"({tokens_today}/{config.DAILY_TOKEN_BUDGET}). Enfriando por 5 min..."
            )
            return False
        return True

    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Lógica de ejecución de la tarea.
        Aquí se puede invocar Gemini, OpenAI, LangGraph, scripts locales, scraping, etc.
        """
        task_id = task["id"]
        task_type = task["task_type"]
        payload = task["payload"]
        logger.info(f"▶️ Procesando tarea ID #{task_id} de tipo '{task_type}'")

        # Simulación de costo de tokens (si usas Gemini/OpenAI, extraes el total_tokens del response)
        estimated_tokens = 250

        # Lógica según el tipo de tarea
        if task_type == "chequeo_salud":
            result = {
                "status": "healthy",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "origen": payload.get("origen", "desconocido"),
                "mensaje": "Todos los subsistemas del agente operan con normalidad."
            }

        elif task_type == "reporte_periodico":
            metrics = self.storage.get_metrics()
            result = {
                "periodo": payload.get("periodo", "1h"),
                "tipo_analisis": payload.get("tipo_analisis", "general"),
                "metricas_actuales": metrics,
                "generado_en": datetime.now(timezone.utc).isoformat(),
                "resumen": f"El agente ha procesado {metrics['completed']} tareas exitosamente hasta el momento."
            }
            estimated_tokens = 500

        elif task_type == "analisis_datos":
            datos = payload.get("datos", [])
            resultado_analisis = f"Se analizaron {len(datos)} elementos. Conclusión: Flujo sin anomalías detectadas."
            result = {
                "elementos_analizados": len(datos),
                "conclusion": resultado_analisis,
                "fecha": datetime.now(timezone.utc).isoformat()
            }
            estimated_tokens = 400

        elif task_type == "auditar_proyecto":
            project_path = payload.get("project_path", ".")
            audit_result = CodeProjectManager.audit_project(project_path)
            result = {
                "tipo": "auditoria_proyecto",
                "proyecto": audit_result["resumen"]["project_name"],
                "ruta": audit_result["resumen"]["project_path"],
                "archivos_totales": audit_result["resumen"]["total_files"],
                "lenguajes": audit_result["resumen"]["languages"],
                "diagnostico": audit_result["diagnostico"],
                "estado_salud": audit_result["estado_salud"],
                "fecha": datetime.now(timezone.utc).isoformat()
            }
            estimated_tokens = 350

        elif task_type == "escanear_proyecto":
            project_path = payload.get("project_path", ".")
            scan_result = CodeProjectManager.scan_project(project_path)
            result = {
                "tipo": "escaneo_proyecto",
                "datos": scan_result,
                "fecha": datetime.now(timezone.utc).isoformat()
            }
            estimated_tokens = 200

        else:
            # Tarea genérica recibida por Webhook
            result = {
                "status": "completado",
                "mensaje": f"Tarea '{task_type}' procesada exitosamente.",
                "payload_recibido": payload,
                "ejecutado_en": datetime.now(timezone.utc).isoformat()
            }

        # Pequeña pausa simulando cómputo/red
        time.sleep(0.5)
        return {"result": result, "tokens_used": estimated_tokens}

    def run_loop(self):
        self.running = True
        logger.info("🟢 Bucle de trabajo autónomo 24/7 activo.")

        while self.running:
            try:
                # 1. Comprobación de seguridad / Circuit Breaker
                if not self.check_circuit_breaker():
                    time.sleep(300)
                    continue

                # 2. Tomar la siguiente tarea de la cola
                task = self.storage.get_next_task()

                if task:
                    task_id = task["id"]
                    try:
                        execution = self.process_task(task)
                        self.storage.complete_task(
                            task_id=task_id,
                            result=execution["result"],
                            tokens_used=execution["tokens_used"]
                        )
                        logger.info(f"✅ Tarea #{task_id} completada exitosamente. (Tokens: {execution['tokens_used']})")
                    except Exception as err:
                        logger.error(f"❌ Error procesando tarea #{task_id}: {err}")
                        self.storage.fail_task(task_id, error_msg=str(err))
                else:
                    # Si no hay tareas, descanso pasivo para no saturar CPU
                    time.sleep(config.WORKER_POLL_INTERVAL)

            except Exception as e:
                logger.critical(f"⚠️ Error no controlado en worker: {e}. Recuperando en 10s...")
                time.sleep(10)

    def stop(self):
        logger.info("🛑 Deteniendo bucle de trabajo del agente...")
        self.running = False
