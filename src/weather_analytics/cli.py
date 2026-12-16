"""
Interface interativa de linha de comando (CLI) da Weather Analytics Platform.
"""

from __future__ import annotations

import os
from typing import Optional

from .analytics import WeatherAnalytics, WeatherVisualization
from .config import Config
from .database import DatabaseManager, initialize_medallion_schema
from .governance import GovernanceService
from .observability import LoggerManager
from .platform import WeatherAnalyticsPlatform
from .security import APIKeyManager


def get_api_key(api_manager: Optional[APIKeyManager] = None) -> str:
    """Obtém API key via variável de ambiente, cofre local criptografado ou prompt."""
    existing_key = os.getenv("OPENWEATHER_API_KEY")
    if existing_key:
        use_existing = input("🔑 API key encontrada no ambiente. Usar? [S/n]: ").strip().lower()
        if use_existing in ("", "s", "sim", "y", "yes"):
            return existing_key

    if api_manager and api_manager.has_temp_key():
        temp_key = api_manager.load_temp_key()
        if temp_key:
            use_temp = input("🔑 API key criptografada encontrada. Usar? [S/n]: ").strip().lower()
            if use_temp in ("", "s", "sim", "y", "yes"):
                return temp_key

    while True:
        api_key = input("🔑 Cole sua OpenWeatherMap API key: ").strip()
        if len(api_key) < 10:
            print("❌ API key inválida ou muito curta.")
            continue
        if api_manager:
            save = input("💾 Salvar temporariamente criptografada (AES-128)? [S/n]: ").strip().lower()
            if save in ("", "s", "sim", "y", "yes"):
                api_manager.save_temp_key(api_key)
        return api_key


class InteractiveMenu:
    """Menu interativo com ETL, Analytics Gold, Governança/Qualidade, Scheduler e Segurança."""

    def __init__(self):
        self.config = Config()
        self.api_key: Optional[str] = None
        self.platform: Optional[WeatherAnalyticsPlatform] = None
        self.running = True
        self.api_manager = APIKeyManager()
        self.logger_manager = LoggerManager(self.config)
        self.governance = GovernanceService(db_path=self.config.DATABASE_PATH)
        self.analytics = WeatherAnalytics(self.config.DATABASE_PATH)
        self.visualization = WeatherVisualization(self.config.DATABASE_PATH)

    def display_menu(self) -> None:
        api_status = "✅ Configurada" if self.api_key else "❌ Não configurada"
        sched_status = (
            "🟢 ATIVO"
            if self.platform and self.platform.scheduler.scheduler_running
            else "🔴 INATIVO"
        )
        print("\n📊 WEATHER ANALYTICS PLATFORM — MENU PRINCIPAL")
        print("=" * 52)
        print(f"🔑 API Key: {api_status}  |  ⏰ Scheduler: {sched_status}")
        print("-" * 52)
        print("1. Executar Pipeline ETL Completo (Bronze -> Silver -> Gold)")
        print("2. Dashboard Executivo (Camada Gold)")
        print("3. Relatório Histórico do Banco de Dados")
        print("4. Relatório de Governança, Qualidade e Catálogo de Dados")
        print("5. Configurar Chave API")
        print("6. Agendamento Automático de Coletas")
        print("7. Consultar Logs de Auditoria")
        print("8. Gerenciar API Key Criptografada")
        print("0. Sair")
        print("=" * 52)

    def ensure_api_key(self) -> bool:
        if not self.api_key:
            self.api_key = get_api_key(self.api_manager)
            if self.api_key:
                self.platform = WeatherAnalyticsPlatform(self.api_key)
                return True
            return False
        return True

    def show_historical_report(self) -> None:
        initialize_medallion_schema(self.config.DATABASE_PATH)
        with DatabaseManager(self.config.DATABASE_PATH) as cursor:
            cursor.execute(
                """
                SELECT region, cities_covered, total_readings,
                       avg_temperature, min_temperature, max_temperature, avg_quality_score
                FROM vw_gold_regional_summary
                """
            )
            rows = cursor.fetchall()
        print("\n📈 RELATÓRIO HISTÓRICO REGIONAL (GOLD)")
        print("-" * 74)
        for r in rows:
            print(
                f"  {r['region']:<14} | Capitais: {r['cities_covered']:>2} | "
                f"Leituras: {r['total_readings']:>4} | Média: {r['avg_temperature']:>5.1f}°C "
                f"({r['min_temperature']:.1f}–{r['max_temperature']:.1f}°C) | DQ: {r['avg_quality_score']:.1f}%"
            )

    def show_governance_report(self) -> None:
        kpis = self.governance.get_governance_kpis()
        audit = self.governance.audit_silver_dataset()
        catalog_check = self.governance.validate_catalog_against_db()
        self.visualization.display_governance_report(kpis, audit, catalog_check)

    def run(self) -> bool:
        initialize_medallion_schema(self.config.DATABASE_PATH)
        while self.running:
            self.display_menu()
            choice = input("🔢 Escolha uma opção (0-8): ").strip()
            if choice == "1":
                if self.ensure_api_key() and self.platform:
                    self.platform.run_complete_analysis()
            elif choice == "2":
                analysis = self.analytics.generate_analysis()
                if analysis:
                    self.visualization.display_executive_dashboard(analysis)
            elif choice == "3":
                self.show_historical_report()
            elif choice == "4":
                self.show_governance_report()
            elif choice == "5":
                self.api_key = get_api_key(self.api_manager)
                if self.api_key:
                    self.platform = WeatherAnalyticsPlatform(self.api_key)
            elif choice == "6":
                if self.ensure_api_key() and self.platform:
                    mins = input("Intervalo em minutos (ex: 60): ").strip()
                    if mins.isdigit() and int(mins) > 0:
                        if self.platform.scheduler.schedule_collection_minutes(int(mins)):
                            self.platform.scheduler.start_scheduler()
            elif choice == "7":
                for ln in self.logger_manager.get_logs(lines=25):
                    print(" ", ln)
            elif choice == "8":
                info = self.api_manager.get_key_info()
                print(f"🔐 Status do cofre local: {info}")
            elif choice == "0":
                if self.platform and self.platform.scheduler.scheduler_running:
                    self.platform.scheduler.stop_scheduler()
                self.running = False
            else:
                print("❌ Opção inválida.")
        return True
