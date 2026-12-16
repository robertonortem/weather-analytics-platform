"""
Serviço de Governança de Dados, Catálogo, Linhagem e Auditoria de Qualidade.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from .config import Config
from .database import DatabaseManager, initialize_medallion_schema
from .quality import DataQualityValidator


class GovernanceService:
    """Coordena linhagem de execuções, auditoria de qualidade e validação de catálogo."""

    def __init__(
        self,
        db_path: Optional[Path] = None,
        catalog_path: Optional[Path] = None,
    ):
        self.db_path = Path(db_path) if db_path else Config.DATABASE_PATH
        self.catalog_path = (
            Path(catalog_path) if catalog_path else Config.DATA_CATALOG_PATH
        )
        self.validator = DataQualityValidator()

    def start_run(
        self,
        pipeline_name: str = "weather_capitals_etl",
        data_source: str = Config.DATA_SOURCE_NAME,
    ) -> str:
        """Registra início de uma execução na tabela de linhagem (`etl_runs`)."""
        run_id = str(uuid.uuid4())
        with DatabaseManager(self.db_path) as cursor:
            cursor.execute(
                """
                INSERT INTO etl_runs (
                    run_id, pipeline_name, data_source, started_at, status
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    pipeline_name,
                    data_source,
                    datetime.now().isoformat(timespec="seconds"),
                    "RUNNING",
                ),
            )
        return run_id

    def finish_run(
        self,
        run_id: str,
        *,
        duration_ms: int,
        api_calls_total: int,
        api_calls_failed: int,
        records_extracted: int,
        records_valid: int,
        records_quarantined: int,
        quality_score_avg: float,
        status: str,
    ) -> None:
        """Atualiza métricas finais de observabilidade e qualidade da execução."""
        with DatabaseManager(self.db_path) as cursor:
            cursor.execute(
                """
                UPDATE etl_runs
                SET finished_at = ?,
                    duration_ms = ?,
                    api_calls_total = ?,
                    api_calls_failed = ?,
                    records_extracted = ?,
                    records_valid = ?,
                    records_quarantined = ?,
                    quality_score_avg = ?,
                    status = ?
                WHERE run_id = ?
                """,
                (
                    datetime.now().isoformat(timespec="seconds"),
                    duration_ms,
                    api_calls_total,
                    api_calls_failed,
                    records_extracted,
                    records_valid,
                    records_quarantined,
                    round(quality_score_avg, 2),
                    status,
                    run_id,
                ),
            )

    def get_governance_kpis(self) -> Dict[str, Any]:
        """Consulta a View Gold `vw_governance_quality_kpis` e histórico recente."""
        initialize_medallion_schema(self.db_path)
        with DatabaseManager(self.db_path) as cursor:
            cursor.execute("SELECT * FROM vw_governance_quality_kpis")
            row = cursor.fetchone()
            kpis = dict(row) if row else {}

            cursor.execute(
                """
                SELECT run_id, pipeline_name, started_at, duration_ms,
                       records_extracted, records_valid, records_quarantined,
                       quality_score_avg, status
                FROM etl_runs
                ORDER BY started_at DESC
                LIMIT 5
                """
            )
            kpis["recent_runs"] = [dict(r) for r in cursor.fetchall()]

            cursor.execute(
                """
                SELECT region, cities_covered, total_readings,
                       avg_temperature, avg_quality_score
                FROM vw_gold_regional_summary
                """
            )
            kpis["regional_gold"] = [dict(r) for r in cursor.fetchall()]
        return kpis

    def audit_silver_dataset(self, sample_limit: int = 500) -> Dict[str, Any]:
        """Audita registros existentes na camada Silver contra o Data Quality Gate."""
        initialize_medallion_schema(self.db_path)
        checked = 0
        valid_count = 0
        total_score = 0.0
        rule_violations: Dict[str, int] = {}

        with DatabaseManager(self.db_path) as cursor:
            cursor.execute(
                """
                SELECT city_name, country, region, state, latitude, longitude,
                       temperature, feels_like, temp_min, temp_max,
                       pressure, humidity, wind_speed, weather_main,
                       weather_description, api_timestamp
                FROM weather_data
                ORDER BY collected_at DESC
                LIMIT ?
                """,
                (sample_limit,),
            )
            for row in cursor.fetchall():
                checked += 1
                res = self.validator.validate_record(dict(row))
                total_score += res.quality_score
                if res.is_valid:
                    valid_count += 1
                for rule in res.failed_rules:
                    key = rule.split("(")[0]
                    rule_violations[key] = rule_violations.get(key, 0) + 1

        avg_score = round(total_score / checked, 2) if checked else 100.0
        pass_rate = round((valid_count / checked) * 100.0, 2) if checked else 100.0
        return {
            "records_audited": checked,
            "records_passed": valid_count,
            "records_failed": checked - valid_count,
            "pass_rate_pct": pass_rate,
            "avg_quality_score": avg_score,
            "rule_violations": rule_violations,
        }

    def validate_catalog_against_db(self) -> Dict[str, Any]:
        """Valida aderência entre `governance/data_catalog.yaml` e o schema SQLite."""
        initialize_medallion_schema(self.db_path)
        catalog = yaml.safe_load(self.catalog_path.read_text(encoding="utf-8"))
        assets: List[Dict[str, Any]] = catalog.get("data_assets", [])

        with DatabaseManager(self.db_path) as cursor:
            cursor.execute(
                "SELECT name, type FROM sqlite_master WHERE type IN ('table', 'view')"
            )
            db_objects = {row[0]: row[1] for row in cursor.fetchall()}

        missing_assets = [
            a["name"] for a in assets if a["name"] not in db_objects
        ]
        return {
            "catalog_version": catalog.get("catalog_version"),
            "catalog_assets_count": len(assets),
            "db_objects_matched": len(assets) - len(missing_assets),
            "missing_assets": missing_assets,
            "is_compliant": len(missing_assets) == 0,
        }

    # Mapeamento política do catálogo -> (tabela, coluna de tempo) usado na retenção.
    RETENTION_TARGETS = {
        "bronze_raw_days": ("weather_raw_bronze", "ingested_at"),
        "silver_curated_days": ("weather_data", "collected_at"),
        "quarantine_days": ("weather_quarantine", "quarantined_at"),
        "audit_runs_days": ("etl_runs", "started_at"),
    }

    def apply_retention(self, dry_run: bool = True) -> Dict[str, Any]:
        """
        Aplica a política de retenção declarada em `governance/data_catalog.yaml`.

        Com ``dry_run=True`` (padrão) apenas conta os registros elegíveis ao expurgo,
        permitindo revisão antes da exclusão definitiva (ciclo de vida do dado).
        """
        initialize_medallion_schema(self.db_path)
        catalog = yaml.safe_load(self.catalog_path.read_text(encoding="utf-8"))
        policy: Dict[str, int] = catalog.get("retention_policy", {})

        results: Dict[str, Dict[str, Any]] = {}
        with DatabaseManager(self.db_path) as cursor:
            for policy_key, (table, ts_column) in self.RETENTION_TARGETS.items():
                days = policy.get(policy_key)
                if days is None:
                    continue
                where = f"julianday({ts_column}) < julianday('now', ?)"
                params = (f"-{int(days)} days",)
                if table == "etl_runs":
                    # Execuções em andamento nunca são expurgadas.
                    where += " AND status != 'RUNNING'"
                cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}", params)
                eligible = cursor.fetchone()[0]
                if not dry_run and eligible:
                    cursor.execute(f"DELETE FROM {table} WHERE {where}", params)
                results[table] = {"retention_days": int(days), "eligible": eligible}

        return {
            "dry_run": dry_run,
            "tables": results,
            "total_eligible": sum(r["eligible"] for r in results.values()),
        }

