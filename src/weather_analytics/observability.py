"""
Observabilidade: logging estruturado, indicadores de progresso e controle de logs.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from .config import Config


class ProgressIndicator:
    """Barra de progresso ASCII para monitoramento de cargas em lote."""

    def __init__(self, total: int, description: str = "Processando"):
        self.total = max(total, 1)
        self.current = 0
        self.description = description
        self.start_time = time.time()

    def update(self, increment: int = 1, message: str = "") -> None:
        self.current += increment
        percentage = min((self.current / self.total) * 100.0, 100.0)
        bar_length = 30
        filled = int(bar_length * min(self.current, self.total) // self.total)
        bar = "█" * filled + "-" * (bar_length - filled)
        print(
            f"\r{self.description}: |{bar}| {percentage:.1f}% "
            f"({self.current}/{self.total}) {message}",
            end="",
            flush=True,
        )
        if self.current >= self.total:
            print()

    def complete(self, message: str = "Concluído") -> None:
        elapsed = time.time() - self.start_time
        print(f"\n✅ {message} em {elapsed:.1f}s")


class LoggerManager:
    """Gerencia logs estruturados em arquivo para auditoria e observabilidade."""

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.logger: Optional[logging.Logger] = None
        self._setup_logging()

    def _setup_logging(self) -> None:
        self.config.LOG_DIR.mkdir(parents=True, exist_ok=True)
        logger_name = f"weather_analytics.{id(self.config.LOG_FILE)}"
        self.logger = logging.getLogger(logger_name)
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False

        if self.logger.handlers:
            return

        file_handler = logging.FileHandler(self.config.LOG_FILE, encoding="utf-8")
        file_handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)

    def info(self, message: str) -> None:
        if self.logger:
            self.logger.info(message)

    def warning(self, message: str) -> None:
        if self.logger:
            self.logger.warning(message)

    def error(self, message: str) -> None:
        if self.logger:
            self.logger.error(message)

    def scheduler_info(self, message: str) -> None:
        self.info(f"[SCHEDULER] {message}")

    def collection_info(self, message: str) -> None:
        self.info(f"[COLLECTION] {message}")

    def governance_info(self, message: str) -> None:
        self.info(f"[GOVERNANCE] {message}")

    def action_log(self, message: str) -> None:
        self.info(f"[ACTION] {message}")

    def get_logs(self, lines: int = 50, date_filter: Optional[str] = None) -> List[str]:
        try:
            if not self.config.LOG_FILE.exists():
                return ["📭 Nenhum log encontrado."]
            all_lines = self.config.LOG_FILE.read_text(encoding="utf-8").splitlines()
            if date_filter:
                all_lines = [ln for ln in all_lines if date_filter in ln]
            return [ln.strip() for ln in all_lines[-lines:]]
        except Exception as exc:
            return [f"❌ Erro ao ler logs: {exc}"]

    def get_log_stats(self) -> Dict[str, Any]:
        try:
            if not self.config.LOG_FILE.exists():
                return {"total_lines": 0, "file_size": 0, "last_modified": None}
            lines = self.config.LOG_FILE.read_text(encoding="utf-8").splitlines()
            stats = self.config.LOG_FILE.stat()
            return {
                "total_lines": len(lines),
                "file_size": stats.st_size,
                "last_modified": datetime.fromtimestamp(stats.st_mtime).strftime(
                    "%d/%m/%Y %H:%M:%S"
                ),
            }
        except Exception as exc:
            return {"error": str(exc)}
