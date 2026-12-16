"""
Agendamento automático com governança de cotas de API (FinOps / Rate Control).
"""

from __future__ import annotations

import threading
import time
from datetime import datetime

import schedule

from .database import DatabaseManager


class SchedulerManager:
    """Gerencia coletas agendadas respeitando margem de segurança da cota diária."""

    def __init__(self, platform):
        self.platform = platform
        self.config = platform.config
        self.logger = platform.logger_manager
        self.scheduler_running = False
        self.scheduler_thread = None
        self.daily_calls_count = 0
        self.last_reset_date = datetime.now().date()

    def get_daily_calls_count(self) -> int:
        today = datetime.now().date()
        if today != self.last_reset_date:
            self.daily_calls_count = 0
            self.last_reset_date = today

        try:
            with DatabaseManager(self.config.DATABASE_PATH) as cursor:
                cursor.execute(
                    "SELECT COUNT(*) FROM weather_data WHERE DATE(collected_at) = ?",
                    (today.isoformat(),),
                )
                self.daily_calls_count = cursor.fetchone()[0]
        except Exception:
            self.daily_calls_count = 0
        return self.daily_calls_count

    def can_execute_collection(self) -> bool:
        daily_calls = self.get_daily_calls_count()
        max_safe = int(self.config.DAILY_LIMIT_FREE * self.config.SAFETY_MARGIN)
        return (max_safe - daily_calls) >= self.config.DAILY_LIMIT_CALLS_PER_CITY

    def get_remaining_calls(self) -> int:
        daily_calls = self.get_daily_calls_count()
        max_safe = int(self.config.DAILY_LIMIT_FREE * self.config.SAFETY_MARGIN)
        return max(0, max_safe - daily_calls)

    def schedule_collection(self, interval_hours: int) -> bool:
        if not self.can_execute_collection():
            print(f"⚠️  Limite diário próximo. Chamadas restantes: {self.get_remaining_calls()}")
            return False
        schedule.clear("weather_collection")
        schedule.every(interval_hours).hours.do(self._scheduled_collection).tag(
            "weather_collection"
        )
        self.logger.scheduler_info(f"Coleta agendada para cada {interval_hours} hora(s)")
        return True

    def schedule_collection_minutes(self, interval_minutes: int) -> bool:
        if not self.can_execute_collection():
            print(f"⚠️  Limite diário próximo. Chamadas restantes: {self.get_remaining_calls()}")
            return False
        schedule.clear("weather_collection")
        schedule.every(interval_minutes).minutes.do(self._scheduled_collection).tag(
            "weather_collection"
        )
        self.logger.scheduler_info(
            f"Coleta agendada para cada {interval_minutes} minuto(s)"
        )
        return True

    def _scheduled_collection(self) -> None:
        self.logger.scheduler_info(
            f"Execução agendada iniciada às {datetime.now().strftime('%H:%M:%S')}"
        )
        if not self.can_execute_collection():
            self.logger.warning(
                f"Coleta cancelada — cota diária atingida (restantes: {self.get_remaining_calls()})"
            )
            return
        try:
            collected = self.platform.etl.collect_all_cities()
            if collected:
                self.logger.collection_info(
                    f"Coleta agendada concluída: {len(collected)} capitais válidas"
                )
            else:
                self.logger.error("Coleta agendada concluída sem registros válidos")
        except Exception as exc:
            self.logger.error(f"Erro na coleta agendada: {exc}")

    def start_scheduler(self) -> None:
        if self.scheduler_running:
            return
        self.scheduler_running = True
        self.scheduler_thread = threading.Thread(
            target=self._run_scheduler, daemon=True
        )
        self.scheduler_thread.start()
        self.logger.scheduler_info("Scheduler iniciado em background")

    def stop_scheduler(self) -> None:
        self.scheduler_running = False
        schedule.clear("weather_collection")
        self.logger.scheduler_info("Scheduler parado")

    def _run_scheduler(self) -> None:
        while self.scheduler_running:
            try:
                schedule.run_pending()
                time.sleep(60)
            except Exception as exc:
                self.logger.error(f"Erro no loop do scheduler: {exc}")
                time.sleep(60)

    def get_scheduler_status(self) -> str:
        if not schedule.get_jobs("weather_collection"):
            return "❌ Nenhum agendamento ativo"
        next_run = schedule.next_run("weather_collection")
        return f"✅ Próxima execução: {next_run.strftime('%d/%m/%Y %H:%M:%S')}"
