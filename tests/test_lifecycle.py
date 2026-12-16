"""Testes de ciclo de vida do dado: imutabilidade da Bronze e política de retenção."""

import sqlite3

import pytest

from weather_analytics.database import DatabaseManager, initialize_medallion_schema
from weather_analytics.governance import GovernanceService


def _insert_bronze(db_path, ingested_at):
    with DatabaseManager(db_path) as cursor:
        cursor.execute(
            """
            INSERT INTO weather_raw_bronze (run_id, city_query, data_source, raw_payload, ingested_at)
            VALUES ('run-x', 'Vitória,BR', 'test', '{}', ?)
            """,
            (ingested_at,),
        )


def test_bronze_layer_is_append_only(tmp_path):
    db_path = tmp_path / "lifecycle.db"
    initialize_medallion_schema(db_path)
    _insert_bronze(db_path, "2026-01-01 00:00:00")

    with pytest.raises(sqlite3.IntegrityError, match="imutavel"):
        with DatabaseManager(db_path) as cursor:
            cursor.execute("UPDATE weather_raw_bronze SET raw_payload = '{\"x\": 1}'")


def test_retention_dry_run_counts_without_deleting_then_apply_purges(tmp_path):
    db_path = tmp_path / "lifecycle.db"
    initialize_medallion_schema(db_path)
    _insert_bronze(db_path, "2000-01-01 00:00:00")  # muito além de 90 dias
    _insert_bronze(db_path, "2999-01-01 00:00:00")  # dentro da janela

    gov = GovernanceService(db_path=db_path)

    dry = gov.apply_retention(dry_run=True)
    assert dry["dry_run"] is True
    assert dry["tables"]["weather_raw_bronze"]["eligible"] == 1
    with DatabaseManager(db_path) as cursor:
        cursor.execute("SELECT COUNT(*) FROM weather_raw_bronze")
        assert cursor.fetchone()[0] == 2

    applied = gov.apply_retention(dry_run=False)
    assert applied["tables"]["weather_raw_bronze"]["eligible"] == 1
    with DatabaseManager(db_path) as cursor:
        cursor.execute("SELECT COUNT(*) FROM weather_raw_bronze")
        assert cursor.fetchone()[0] == 1


def test_retention_never_purges_running_etl_runs(tmp_path):
    db_path = tmp_path / "lifecycle.db"
    initialize_medallion_schema(db_path)
    with DatabaseManager(db_path) as cursor:
        cursor.executemany(
            """
            INSERT INTO etl_runs (run_id, pipeline_name, data_source, started_at, status)
            VALUES (?, 'p', 's', '2000-01-01T00:00:00', ?)
            """,
            [("old-ok", "SUCCESS"), ("old-running", "RUNNING")],
        )

    result = GovernanceService(db_path=db_path).apply_retention(dry_run=False)
    assert result["tables"]["etl_runs"]["eligible"] == 1
    with DatabaseManager(db_path) as cursor:
        cursor.execute("SELECT run_id FROM etl_runs")
        assert [r[0] for r in cursor.fetchall()] == ["old-running"]
