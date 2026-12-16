"""
Camada de persistência e Arquitetura Medallion (Bronze / Silver / Gold) em SQLite.

- Bronze (`weather_raw_bronze`): payload JSON bruto imutável + metadados de ingestão.
- Silver (`weather_data`): registros validados pelo Data Quality Gate com linhagem.
- Quarentena (`weather_quarantine`): registros reprovados com diagnóstico de regras.
- Observabilidade/Linhagem (`etl_runs`): auditoria de execuções, duração, cotas e score.
- Gold (Views SQL): camadas analíticas prontas para consumo executivo e governança.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Set


class DatabaseManager:
    """Context manager transacional para conexões SQLite."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn: sqlite3.Connection | None = None

    def __enter__(self) -> sqlite3.Cursor:
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        return self.conn.cursor()

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self.conn is not None:
            if exc_type is None:
                self.conn.commit()
            else:
                self.conn.rollback()
            self.conn.close()


def _existing_columns(cursor: sqlite3.Cursor, table_name: str) -> Set[str]:
    cursor.execute(f"PRAGMA table_info({table_name})")
    return {row[1] for row in cursor.fetchall()}


def initialize_medallion_schema(db_path: Path) -> None:
    """
    Cria/migra de forma idempotente todas as tabelas Bronze, Silver, Quarentena,
    Linhagem (etl_runs) e Views Gold preservando integralmente dados legados.
    """
    with DatabaseManager(db_path) as cursor:
        # 1. Tabela de Linhagem e Observabilidade de Execuções (ETL Runs)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS etl_runs (
                run_id TEXT PRIMARY KEY,
                pipeline_name TEXT NOT NULL,
                data_source TEXT NOT NULL,
                started_at TIMESTAMP NOT NULL,
                finished_at TIMESTAMP,
                duration_ms INTEGER,
                api_calls_total INTEGER DEFAULT 0,
                api_calls_failed INTEGER DEFAULT 0,
                records_extracted INTEGER DEFAULT 0,
                records_valid INTEGER DEFAULT 0,
                records_quarantined INTEGER DEFAULT 0,
                quality_score_avg REAL DEFAULT 0.0,
                status TEXT NOT NULL
            )
            """
        )

        # 2. Camada Bronze: payload bruto JSON com metadados de ingestão
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS weather_raw_bronze (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                city_query TEXT NOT NULL,
                data_source TEXT NOT NULL,
                raw_payload TEXT NOT NULL,
                http_status INTEGER DEFAULT 200,
                ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # 3. Camada Silver: tabela principal validada (compatível com schema v1)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS weather_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                city_name TEXT NOT NULL,
                country TEXT NOT NULL,
                region TEXT,
                state TEXT,
                latitude REAL,
                longitude REAL,
                temperature REAL NOT NULL,
                feels_like REAL NOT NULL,
                temp_min REAL,
                temp_max REAL,
                pressure REAL NOT NULL,
                humidity INTEGER NOT NULL,
                wind_speed REAL,
                wind_direction INTEGER,
                weather_main TEXT NOT NULL,
                weather_description TEXT NOT NULL,
                cloudiness INTEGER,
                visibility INTEGER,
                api_timestamp TIMESTAMP NOT NULL,
                collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                data_source TEXT DEFAULT 'openweathermap_current_weather_v2.5',
                run_id TEXT,
                quality_score REAL DEFAULT 100.0,
                UNIQUE(city_name, api_timestamp)
            )
            """
        )

        # Migração segura para bancos legados (sem perder registros existentes)
        silver_cols = _existing_columns(cursor, "weather_data")
        if "data_source" not in silver_cols:
            cursor.execute(
                "ALTER TABLE weather_data ADD COLUMN data_source TEXT "
                "DEFAULT 'openweathermap_current_weather_v2.5'"
            )
        if "run_id" not in silver_cols:
            cursor.execute("ALTER TABLE weather_data ADD COLUMN run_id TEXT")
        if "quality_score" not in silver_cols:
            cursor.execute(
                "ALTER TABLE weather_data ADD COLUMN quality_score REAL DEFAULT 100.0"
            )

        # 4. Tabela de Quarentena (Data Quality Gate)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS weather_quarantine (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                city_name TEXT,
                data_source TEXT NOT NULL,
                raw_record TEXT NOT NULL,
                failed_rules TEXT NOT NULL,
                quality_score REAL NOT NULL,
                quarantined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # 4.1 Imutabilidade da camada Bronze: payload bruto nunca é alterado.
        # Remoções só ocorrem pela política de retenção (GovernanceService.apply_retention).
        cursor.execute(
            """
            CREATE TRIGGER IF NOT EXISTS trg_bronze_immutable
            BEFORE UPDATE ON weather_raw_bronze
            BEGIN
                SELECT RAISE(ABORT, 'weather_raw_bronze e imutavel (append-only)');
            END
            """
        )

        # 5. Índices de performance e rastreabilidade
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_city_time "
            "ON weather_data(city_name, collected_at)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_temperature ON weather_data(temperature)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_silver_run_id ON weather_data(run_id)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_bronze_run_id ON weather_raw_bronze(run_id)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_quarantine_run_id "
            "ON weather_quarantine(run_id)"
        )

        # 6. Camada Gold (Views Analíticas e de Governança)
        cursor.execute("DROP VIEW IF EXISTS vw_gold_city_latest")
        cursor.execute(
            """
            CREATE VIEW vw_gold_city_latest AS
            SELECT w.city_name,
                   w.state,
                   w.region,
                   w.temperature,
                   w.feels_like,
                   w.temp_min,
                   w.temp_max,
                   w.humidity,
                   w.pressure,
                   w.wind_speed,
                   w.weather_main,
                   w.weather_description,
                   w.quality_score,
                   w.data_source,
                   w.api_timestamp,
                   w.collected_at
            FROM weather_data w
            INNER JOIN (
                SELECT city_name, MAX(collected_at) AS max_collected
                FROM weather_data
                GROUP BY city_name
            ) latest
                ON w.city_name = latest.city_name
               AND w.collected_at = latest.max_collected
            """
        )

        cursor.execute("DROP VIEW IF EXISTS vw_gold_regional_summary")
        cursor.execute(
            """
            CREATE VIEW vw_gold_regional_summary AS
            SELECT region,
                   COUNT(DISTINCT city_name) AS cities_covered,
                   COUNT(*) AS total_readings,
                   ROUND(AVG(temperature), 2) AS avg_temperature,
                   ROUND(MIN(temperature), 2) AS min_temperature,
                   ROUND(MAX(temperature), 2) AS max_temperature,
                   ROUND(AVG(humidity), 1) AS avg_humidity,
                   ROUND(AVG(pressure), 1) AS avg_pressure,
                   ROUND(AVG(COALESCE(quality_score, 100.0)), 2) AS avg_quality_score
            FROM weather_data
            WHERE region IS NOT NULL AND region != 'Unknown'
            GROUP BY region
            ORDER BY avg_temperature DESC
            """
        )

        cursor.execute("DROP VIEW IF EXISTS vw_governance_quality_kpis")
        cursor.execute(
            """
            CREATE VIEW vw_governance_quality_kpis AS
            SELECT
                (SELECT COUNT(*) FROM weather_raw_bronze) AS bronze_total_records,
                (SELECT COUNT(*) FROM weather_data) AS silver_total_records,
                (SELECT COUNT(*) FROM weather_quarantine) AS quarantine_total_records,
                (SELECT COUNT(DISTINCT city_name) FROM weather_data) AS silver_unique_cities,
                (SELECT COUNT(*) FROM weather_data
                 WHERE region IS NULL OR region = 'Unknown') AS silver_unknown_region_count,
                (SELECT ROUND(AVG(COALESCE(quality_score, 100.0)), 2)
                 FROM weather_data) AS silver_avg_quality_score,
                (SELECT COUNT(*) FROM etl_runs) AS tracked_etl_runs,
                (SELECT MAX(collected_at) FROM weather_data) AS last_silver_ingestion_at
            """
        )
