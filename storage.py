import sqlite3
import json
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
import config

class TaskStorage:
    def __init__(self, db_path: str = config.DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        # WAL mode permite lecturas y escrituras concurrentes sin bloquear
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_type TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    priority INTEGER DEFAULT 1,
                    status TEXT DEFAULT 'pending', -- pending, processing, completed, failed
                    retries INTEGER DEFAULT 0,
                    result TEXT,
                    error TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_tasks_status_priority 
                ON tasks(status, priority DESC, id ASC);

                CREATE TABLE IF NOT EXISTS daily_token_usage (
                    usage_date TEXT PRIMARY KEY,
                    tokens_used INTEGER DEFAULT 0,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

    def enqueue_task(self, task_type: str, payload: Dict[str, Any], priority: int = 1) -> int:
        """Encola una nueva tarea desde API, Webhook o Cron."""
        payload_json = json.dumps(payload, ensure_ascii=False)
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO tasks (task_type, payload, priority, status)
                VALUES (?, ?, ?, 'pending')
            """, (task_type, payload_json, priority))
            return cursor.lastrowid

    def get_next_task(self) -> Optional[Dict[str, Any]]:
        """Extrae la siguiente tarea de mayor prioridad atómicamente."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, task_type, payload, priority, retries 
                FROM tasks 
                WHERE status = 'pending' 
                ORDER BY priority DESC, id ASC 
                LIMIT 1
            """)
            row = cursor.fetchone()
            if not row:
                return None

            task_id = row["id"]
            cursor.execute("""
                UPDATE tasks 
                SET status = 'processing', updated_at = CURRENT_TIMESTAMP 
                WHERE id = ?
            """, (task_id,))
            
            return {
                "id": task_id,
                "task_type": row["task_type"],
                "payload": json.loads(row["payload"]),
                "priority": row["priority"],
                "retries": row["retries"]
            }

    def complete_task(self, task_id: int, result: Dict[str, Any], tokens_used: int = 0):
        """Marca la tarea como completada y registra el resultado."""
        result_json = json.dumps(result, ensure_ascii=False)
        with self._get_connection() as conn:
            conn.execute("""
                UPDATE tasks 
                SET status = 'completed', result = ?, updated_at = CURRENT_TIMESTAMP 
                WHERE id = ?
            """, (result_json, task_id))
        
        if tokens_used > 0:
            self.record_tokens(tokens_used)

    def fail_task(self, task_id: int, error_msg: str, max_retries: int = config.MAX_RETRIES):
        """Maneja fallos: reintenta si no supera el límite de reintentos."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT retries FROM tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()
            retries = row["retries"] if row else 0

            if retries < max_retries:
                cursor.execute("""
                    UPDATE tasks 
                    SET status = 'pending', retries = retries + 1, error = ?, updated_at = CURRENT_TIMESTAMP 
                    WHERE id = ?
                """, (error_msg, task_id))
            else:
                cursor.execute("""
                    UPDATE tasks 
                    SET status = 'failed', error = ?, updated_at = CURRENT_TIMESTAMP 
                    WHERE id = ?
                """, (error_msg, task_id))

    def record_tokens(self, count: int):
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO daily_token_usage (usage_date, tokens_used)
                VALUES (?, ?)
                ON CONFLICT(usage_date) DO UPDATE SET
                    tokens_used = tokens_used + excluded.tokens_used,
                    updated_at = CURRENT_TIMESTAMP
            """, (today, count))

    def get_tokens_today(self) -> int:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT tokens_used FROM daily_token_usage WHERE usage_date = ?", (today,))
            row = cursor.fetchone()
            return row["tokens_used"] if row else 0

    def get_metrics(self) -> Dict[str, Any]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    COUNT(CASE WHEN status = 'pending' THEN 1 END) as pending,
                    COUNT(CASE WHEN status = 'processing' THEN 1 END) as processing,
                    COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
                    COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed,
                    COUNT(*) as total
                FROM tasks
            """)
            stats = dict(cursor.fetchone())
            stats["tokens_today"] = self.get_tokens_today()
            return stats

    def get_recent_tasks(self, limit: int = 10) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, task_type, priority, status, retries, created_at, updated_at
                FROM tasks
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))
            return [dict(row) for row in cursor.fetchall()]
