"""
Orquestrador principal da Weather Analytics Platform.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from .analytics import WeatherAnalytics, WeatherVisualization
from .config import Config
from .etl import WeatherETL
from .governance import GovernanceService
from .observability import LoggerManager
from .scheduler import SchedulerManager


class WeatherAnalyticsPlatform:
    """Coordena ETL Medallion, Governança, Analytics, Visualização e Scheduler."""

    def __init__(self, api_key: str, db_path: Optional[Path] = None):
        self.api_key = api_key
        self.config = Config()
        self.db_path = Path(db_path) if db_path else self.config.DATABASE_PATH
        self.logger_manager = LoggerManager(self.config)
        self.etl = WeatherETL(
            api_key,
            logger_manager=self.logger_manager,
            db_path=self.db_path,
            config=self.config,
        )
        self.governance = GovernanceService(db_path=self.db_path)
        self.analytics = WeatherAnalytics(self.db_path)
        self.visualization = WeatherVisualization(self.db_path)
        self.scheduler = SchedulerManager(self)

    def run_complete_analysis(self) -> bool:
        """Executa pipeline ponta a ponta (Bronze -> Quality Gate -> Silver -> Gold)."""
        print("🚀 WEATHER ANALYTICS PLATFORM")
        print("=" * 64)
        print("Arquitetura Medallion · Governança & Qualidade de Dados")
        print("=" * 64)
        try:
            if not self.etl.setup_database():
                return False
            collected = self.etl.collect_all_cities()
            if not collected:
                print("❌ Nenhum dado válido foi coletado.")
                return False

            analysis = self.analytics.generate_analysis()
            if not analysis:
                print("❌ Falha na geração da análise Gold.")
                return False

            self.visualization.display_executive_dashboard(analysis)
            return True
        except Exception as exc:
            self.logger_manager.error(f"Erro na execução completa: {exc}")
            print(f"❌ Erro no sistema: {exc}")
            return False

    def run_governance_audit(self) -> bool:
        """Executa auditoria de governança, qualidade e catálogo sem exigir chamada de API."""
        kpis = self.governance.get_governance_kpis()
        audit = self.governance.audit_silver_dataset()
        catalog_check = self.governance.validate_catalog_against_db()
        self.visualization.display_governance_report(kpis, audit, catalog_check)
        return catalog_check["is_compliant"]
