import os
from pathlib import Path
from typing import Dict, Any, List

class CodeProjectManager:
    """Herramienta para que el agente inspeccione y trabaje sobre proyectos de software."""
    
    EXTENSIONS = {
        ".py": "Python",
        ".js": "JavaScript",
        ".ts": "TypeScript",
        ".tsx": "React/TypeScript",
        ".jsx": "React/JavaScript",
        ".html": "HTML",
        ".css": "CSS",
        ".json": "JSON",
        ".sql": "SQL",
        ".md": "Markdown"
    }

    @classmethod
    def scan_project(cls, project_dir: str) -> Dict[str, Any]:
        """Escanea cualquier carpeta de proyecto y genera un inventario completo."""
        p = Path(project_dir).resolve()
        if not p.exists() or not p.is_dir():
            raise ValueError(f"La ruta del proyecto no existe o no es un directorio: {project_dir}")

        total_files = 0
        file_types: Dict[str, int] = {}
        detected_configs: List[str] = []
        key_files = ["requirements.txt", "package.json", "pyproject.toml", "Dockerfile", "README.md", ".gitignore"]

        # Ignorar carpetas pesadas/temporales
        ignored_dirs = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"}

        for root, dirs, files in os.walk(p):
            dirs[:] = [d for d in dirs if d not in ignored_dirs]
            for file in files:
                total_files += 1
                ext = Path(file).suffix.lower()
                lang = cls.EXTENSIONS.get(ext, "Otros")
                file_types[lang] = file_types.get(lang, 0) + 1

                if file in key_files and file not in detected_configs:
                    detected_configs.append(file)

        return {
            "project_name": p.name,
            "project_path": str(p),
            "total_files": total_files,
            "languages": file_types,
            "configuration_files": detected_configs,
            "has_readme": "README.md" in detected_configs,
            "has_docker": "Dockerfile" in detected_configs
        }

    @classmethod
    def audit_project(cls, project_dir: str) -> Dict[str, Any]:
        """Audita buenas prácticas y genera sugerencias de actualización."""
        scan = cls.scan_project(project_dir)
        suggestions: List[str] = []

        if not scan["has_readme"]:
            suggestions.append("[ALERTA] Falta README.md. El agente puede generar una documentacion inicial.")
        
        if not scan["has_docker"]:
            suggestions.append("[SUGERENCIA] Considera agregar un Dockerfile para despliegue y portabilidad.")

        if "Python" in scan["languages"] and "requirements.txt" not in scan["configuration_files"] and "pyproject.toml" not in scan["configuration_files"]:
            suggestions.append("[ALERTA] Proyecto Python sin archivo de dependencias explicito (requirements.txt o pyproject.toml).")

        if "JavaScript" in scan["languages"] and "package.json" not in scan["configuration_files"]:
            suggestions.append("[ALERTA] Proyecto JavaScript sin package.json detectado.")

        if not suggestions:
            suggestions.append("[OK] Estructura base limpia y bien configurada.")

        return {
            "resumen": scan,
            "diagnostico": suggestions,
            "estado_salud": "Bueno" if len(suggestions) <= 1 else "Requiere atención"
        }
