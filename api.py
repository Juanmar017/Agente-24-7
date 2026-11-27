import logging
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from storage import TaskStorage

logger = logging.getLogger("API")

app = FastAPI(
    title="Agente Autónomo 24/7 - API & Webhooks",
    description="Endpoint para enviar tareas y monitorear el estado del agente.",
    version="1.0.0"
)

# Instancia compartida de storage
storage = TaskStorage()

class TaskCreateRequest(BaseModel):
    task_type: str = Field(..., example="analisis_datos", description="Tipo o nombre de la tarea")
    payload: Dict[str, Any] = Field(default_factory=dict, description="Datos o parámetros de entrada")
    priority: int = Field(default=1, ge=1, le=10, description="Prioridad (1-10, mayor número se procesa primero)")

class WebhookGenericRequest(BaseModel):
    event: str = Field(default="webhook_externo", example="nuevo_registro")
    data: Dict[str, Any] = Field(default_factory=dict)
    priority: Optional[int] = 2

@app.get("/")
def read_root():
    return {
        "agente": "Online 24/7",
        "docs": "/docs",
        "endpoints": ["/status", "/tasks", "/tasks/webhook"]
    }

@app.get("/status")
def get_agent_status():
    """Retorna las métricas operativas y el consumo de tokens de hoy."""
    return storage.get_metrics()

@app.get("/tasks/recent")
def get_recent_tasks():
    """Retorna las tareas más recientes registradas en la cola."""
    return storage.get_recent_tasks(limit=15)

@app.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(req: TaskCreateRequest):
    """Encola una tarea personalizada para ser procesada por el agente autónomo."""
    task_id = storage.enqueue_task(
        task_type=req.task_type,
        payload=req.payload,
        priority=req.priority
    )
    logger.info(f"📥 Tarea encolada vía API: ID #{task_id} ({req.task_type})")
    return {
        "status": "encolada",
        "task_id": task_id,
        "priority": req.priority,
        "message": "La tarea ha sido registrada y el agente la procesará según su prioridad."
    }

@app.post("/tasks/webhook", status_code=status.HTTP_201_CREATED)
def receive_webhook(req: WebhookGenericRequest):
    """Endpoint simplificado para recibir webhooks de n8n, Make, Stripe, GitHub, etc."""
    task_id = storage.enqueue_task(
        task_type=f"webhook_{req.event}",
        payload=req.data,
        priority=req.priority or 2
    )
    logger.info(f"⚡ Webhook recibido: ID #{task_id} para evento '{req.event}'")
    return {
        "status": "recibido",
        "task_id": task_id,
        "event": req.event
    }
