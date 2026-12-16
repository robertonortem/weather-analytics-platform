"""Testes de integração do pipeline ETL Medallion (Bronze -> Quality Gate -> Silver/Quarentena -> Gold)."""

import sqlite3
from unittest.mock import MagicMock, patch

from weather_analytics.analytics import WeatherAnalytics
from weather_analytics.database import DatabaseManager, initialize_medallion_schema
from weather_analytics.etl import WeatherETL
from weather_analytics.governance import GovernanceService


def _mock_openweather_payload(name="Vitoria", temp=26.5, humidity=70, lat=-20.31, lon=-40.31):
    return {
        "name": name,
        "coord": {"lat": lat, "lon": lon},
        "sys": {"country": "BR"},
        "main": {
            "temp": temp,
            "feels_like": temp + 1.0 if temp is not None else None,
            "temp_min": temp - 1.0 if temp is not None else None,
            "temp_max": temp + 1.5 if temp is not None else None,
            "pressure": 1014,
            "humidity": humidity,
        },
        "wind": {"speed": 3.5, "deg": 120},
        "clouds": {"all": 20},
        "visibility": 10000,
        "weather": [{"main": "Clear", "description": "céu limpo"}],
        "dt": 1758820000,
    }


def test_canonical_city_normalization_avoids_unknown_region(tmp_path):
    db_path = tmp_path / "test_weather.db"
    etl = WeatherETL(api_key="dummy-key-12345", logger_manager=None, db_path=db_path)
    etl.setup_database()

    # API devolve 'Vitoria' sem acento; enriquecimento deve resolver para Vitória/ES/Sudeste
    payload = _mock_openweather_payload(name="Vitoria")
    record = etl.transform_raw_payload(payload, canonical_city="Vitória", run_id="run-1")
    assert record["city_name"] == "Vitória"
    assert record["state"] == "ES"
    assert record["region"] == "Sudeste"


def test_medallion_routes_valid_to_silver_and_invalid_to_quarantine(tmp_path):
    db_path = tmp_path / "medallion.db"
    etl = WeatherETL(api_key="dummy-key-12345", logger_manager=None, db_path=db_path)
    etl.setup_database()

    run_id = etl.governance.start_run()
    good_payload = _mock_openweather_payload(name="Vitória", temp=27.0, humidity=68)
    bad_payload = _mock_openweather_payload(name="Manaus", temp=None, humidity=150, lat=-3.1, lon=-60.0)

    etl.save_bronze(run_id, "Vitória,BR", good_payload)
    etl.save_bronze(run_id, "Manaus,BR", bad_payload)

    good_rec = etl.transform_raw_payload(good_payload, canonical_city="Vitória", run_id=run_id)
    bad_rec = etl.transform_raw_payload(bad_payload, canonical_city="Manaus", run_id=run_id)

    assert etl.save_weather_data(good_rec, run_id=run_id) is True
    assert etl.save_weather_data(bad_rec, run_id=run_id) is False

    gov = GovernanceService(db_path=db_path)
    kpis = gov.get_governance_kpis()
    assert kpis["bronze_total_records"] == 2
    assert kpis["silver_total_records"] == 1
    assert kpis["quarantine_total_records"] == 1

    # Gold View deve refletir apenas registros Silver válidos
    analytics = WeatherAnalytics(db_path=db_path).generate_analysis()
    assert analytics["total_records"] == 1
    assert analytics["unique_cities"] == 1
    assert analytics["avg_temperature"] == 27.0


def test_legacy_database_migration_preserves_existing_rows(tmp_path):
    db_path = tmp_path / "legacy.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE weather_data (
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
            UNIQUE(city_name, api_timestamp)
        )
        """
    )
    conn.execute(
        """
        INSERT INTO weather_data (
            city_name, country, region, state, latitude, longitude,
            temperature, feels_like, temp_min, temp_max, pressure, humidity,
            weather_main, weather_description, api_timestamp
        ) VALUES ('Vitória', 'BR', 'Sudeste', 'ES', -20.31, -40.31,
                  25.0, 26.0, 24.0, 27.0, 1013.0, 70, 'Clear', 'céu limpo', '2025-09-25 16:00:00')
        """
    )
    conn.commit()
    conn.close()

    # Migração idempotente deve adicionar colunas de linhagem sem perder dados
    initialize_medallion_schema(db_path)
    initialize_medallion_schema(db_path)

    with DatabaseManager(db_path) as cursor:
        cursor.execute("SELECT city_name, data_source, quality_score FROM weather_data")
        row = cursor.fetchone()
        assert row["city_name"] == "Vitória"
        assert row["data_source"] == "openweathermap_current_weather_v2.5"
        assert row["quality_score"] == 100.0


def test_retry_backoff_recovers_after_transient_error(tmp_path):
    db_path = tmp_path / "retry.db"
    etl = WeatherETL(api_key="dummy-key-12345", logger_manager=None, db_path=db_path)
    etl.config.API_RETRY_BACKOFF_BASE = 0.0  # Sem espera real no teste

    ok_resp = MagicMock()
    ok_resp.raise_for_status.return_value = None
    ok_resp.json.return_value = _mock_openweather_payload(name="Vitória")

    import requests

    with patch("weather_analytics.etl.requests.get") as mock_get:
        mock_get.side_effect = [requests.exceptions.Timeout("timeout"), ok_resp]
        fetched = etl.fetch_weather_data("Vitória,BR", run_id="run-retry")

    assert fetched is not None
    _raw, rec = fetched
    assert rec["city_name"] == "Vitória"
    assert etl.stats["api_calls"] == 2
    assert etl.stats["failed_calls"] == 1
    assert etl.stats["successful_calls"] == 1
