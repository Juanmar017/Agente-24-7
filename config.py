import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

load_dotenv(BASE_DIR / ".env")

# Configuración de base de datos
DB_PATH = os.getenv("DB_PATH", str(DATA_DIR / "tasks.db"))

# Configuración del servidor Webhook / API
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))

# Control de Costos & Circuit Breaker
DAILY_TOKEN_BUDGET = int(os.getenv("DAILY_TOKEN_BUDGET", "500000"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))

# Polling Interval del worker (segundos) cuando no hay tareas
WORKER_POLL_INTERVAL = float(os.getenv("WORKER_POLL_INTERVAL", "3.0"))

# API Keys opcionales para integración con LLM
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
