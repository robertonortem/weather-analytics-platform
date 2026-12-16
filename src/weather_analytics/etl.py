"""
Pipeline ETL com Arquitetura Medallion, Resiliência (Retry/Backoff) e Data Quality Gate.

Fluxo ponta a ponta:
  OpenWeatherMap API -> Retry/Backoff -> Bronze (`weather_raw_bronze`)
  -> Transformação & Enriquecimento Regional Canônico
  -> Data Quality Gate -> Silver (`weather_data`) ou Quarentena (`weather_quarantine`)
  -> Linhagem & Observabilidade (`etl_runs`)
"""

from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

from .config import Config
from .database import DatabaseManager, initialize_medallion_schema
from .governance import GovernanceService
from .observability import LoggerManager, ProgressIndicator
from .quality import DataQualityValidator


class WeatherETL:
    """Pipeline ETL governado para coleta das 27 capitais brasileiras."""

    def __init__(
        self,
        api_key: str,
        logger_manager: Optional[LoggerManager] = None,
        db_path: Optional[Path] = None,
        config: Optional[Config] = None,
    ):
        self.api_key = api_key
        self.config = config or Config()
        self.db_path = Path(db_path) if db_path else self.config.DATABASE_PATH
        self.logger_manager = logger_manager
        self.validator = DataQualityValidator()
        self.governance = GovernanceService(db_path=self.db_path)
        self.stats: Dict[str, Any] = {
            "run_id": None,
            "api_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "records_inserted": 0,
            "records_quarantined": 0,
            "quality_score_avg": 0.0,
        }

    def _log_info(self, message: str) -> None:
        if self.logger_manager:
            self.logger_manager.info(message)

    def _log_warning(self, message: str) -> None:
        if self.logger_manager:
            self.logger_manager.warning(message)

    def _log_error(self, message: str) -> None:
        if self.logger_manager:
            self.logger_manager.error(message)

    def setup_database(self) -> bool:
        """Inicializa/migra o schema Medallion (Bronze, Silver, Quarentena, Gold)."""
        try:
            initialize_medallion_schema(self.db_path)
            return True
        except Exception as exc:
            self._log_error(f"Erro ao configurar banco Medallion: {exc}")
            print(f"❌ Erro ao configurar banco: {exc}")
            return False

    def _request_with_retry(self, city_query: str) -> Optional[Dict[str, Any]]:
        """Executa chamada HTTP com retry e backoff exponencial."""
        url = f"{self.config.API_BASE_URL}/weather"
        params = {
            "q": city_query,
            "appid": self.api_key,
            "units": "metric",
            "lang": "pt_br",
        }
        last_error: Optional[Exception] = None

        for attempt in range(1, self.config.API_MAX_RETRIES + 1):
            try:
                self.stats["api_calls"] += 1
                response = requests.get(
                    url, params=params, timeout=self.config.API_TIMEOUT
                )
                response.raise_for_status()
                self.stats["successful_calls"] += 1
                return response.json()
            except requests.exceptions.RequestException as exc:
                last_error = exc
                self.stats["failed_calls"] += 1
                if attempt < self.config.API_MAX_RETRIES:
                    wait = self.config.API_RETRY_BACKOFF_BASE * (2 ** (attempt - 1))
                    self._log_warning(
                        f"Tentativa {attempt}/{self.config.API_MAX_RETRIES} falhou para "
                        f"{city_query}; aguardando {wait:.1f}s ({exc})"
                    )
                    time.sleep(wait)

        self._log_error(f"Erro definitivo na API para {city_query}: {last_error}")
        return None

    def transform_raw_payload(
        self,
        raw_payload: Dict[str, Any],
        canonical_city: Optional[str] = None,
        run_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Transforma payload bruto da API em registro estruturado com enriquecimento
        regional canônico (preservando None em vez de mascarar com 0.0).
        """
        main = raw_payload.get("main") or {}
        weather_list = raw_payload.get("weather") or [{}]
        weather = weather_list[0] if isinstance(weather_list, list) and weather_list else {}
        wind = raw_payload.get("wind") or {}
        clouds = raw_payload.get("clouds") or {}
        sys_info = raw_payload.get("sys") or {}
        coord = raw_payload.get("coord") or {}

        api_city_name = raw_payload.get("name")
        meta = self.config.resolve_city_metadata(api_city_name, fallback_city=canonical_city)
        resolved_city = (
            str(meta["name"])
            if meta
            else (api_city_name or canonical_city or "Unknown")
        )
        resolved_region = str(meta["region"]) if meta else "Unknown"
        resolved_state = str(meta["state"]) if meta else "Unknown"

        raw_dt = raw_payload.get("dt")
        api_timestamp = (
            datetime.fromtimestamp(raw_dt)
            if isinstance(raw_dt, (int, float)) and raw_dt > 0
            else None
        )

        return {
            "city_name": resolved_city,
            "country": sys_info.get("country", "BR"),
            "region": resolved_region,
            "state": resolved_state,
            "latitude": coord.get("lat"),
            "longitude": coord.get("lon"),
            "temperature": main.get("temp"),
            "feels_like": main.get("feels_like"),
            "temp_min": main.get("temp_min", main.get("temp")),
            "temp_max": main.get("temp_max", main.get("temp")),
            "pressure": main.get("pressure"),
            "humidity": main.get("humidity"),
            "wind_speed": wind.get("speed"),
            "wind_direction": wind.get("deg"),
            "weather_main": weather.get("main"),
            "weather_description": weather.get("description"),
            "cloudiness": clouds.get("all"),
            "visibility": raw_payload.get("visibility"),
            "api_timestamp": api_timestamp,
            "data_source": self.config.DATA_SOURCE_NAME,
            "run_id": run_id,
        }

    def fetch_weather_data(
        self,
        city: str,
        run_id: Optional[str] = None,
    ) -> Optional[Tuple[Dict[str, Any], Dict[str, Any]]]:
        """Extrai payload bruto da API e retorna (raw_payload, transformed_record)."""
        raw_payload = self._request_with_retry(city)
        if raw_payload is None:
            return None
        canonical = city.split(",")[0].strip()
        record = self.transform_raw_payload(
            raw_payload, canonical_city=canonical, run_id=run_id
        )
        return raw_payload, record

    def save_bronze(
        self,
        run_id: str,
        city_query: str,
        raw_payload: Dict[str, Any],
    ) -> None:
        """Persiste payload JSON bruto na camada Bronze para auditoria e reprocessamento."""
        with DatabaseManager(self.db_path) as cursor:
            cursor.execute(
                """
                INSERT INTO weather_raw_bronze (
                    run_id, city_query, data_source, raw_payload, http_status
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    city_query,
                    self.config.DATA_SOURCE_NAME,
                    json.dumps(raw_payload, ensure_ascii=False),
                    200,
                ),
            )

    def save_quarantine(
        self,
        run_id: str,
        record: Dict[str, Any],
        failed_rules: List[str],
        quality_score: float,
    ) -> None:
        """Encaminha registro reprovado no Data Quality Gate para quarentena."""
        serializable = {
            k: (v.isoformat() if isinstance(v, datetime) else v)
            for k, v in record.items()
        }
        with DatabaseManager(self.db_path) as cursor:
            cursor.execute(
                """
                INSERT INTO weather_quarantine (
                    run_id, city_name, data_source, raw_record,
                    failed_rules, quality_score
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    record.get("city_name"),
                    record.get("data_source", self.config.DATA_SOURCE_NAME),
                    json.dumps(serializable, ensure_ascii=False),
                    "; ".join(failed_rules),
                    quality_score,
                ),
            )
        self.stats["records_quarantined"] += 1

    def save_weather_data(
        self,
        weather_data: Dict[str, Any],
        run_id: Optional[str] = None,
    ) -> bool:
        """
        Aplica Data Quality Gate e grava na camada Silver (`weather_data`)
        ou desvia para `weather_quarantine` quando houver violação de contrato.
        """
        effective_run_id = run_id or weather_data.get("run_id") or "manual-direct"
        quality = self.validator.validate_record(weather_data)

        if not quality.is_valid:
            self.save_quarantine(
                run_id=effective_run_id,
                record=weather_data,
                failed_rules=quality.failed_rules,
                quality_score=quality.quality_score,
            )
            self._log_warning(
                f"[DATA_QUALITY] Registro em quarentena ({weather_data.get('city_name')}): "
                f"{'; '.join(quality.failed_rules)}"
            )
            return False

        try:
            with DatabaseManager(self.db_path) as cursor:
                cursor.execute(
                    """
                    INSERT OR REPLACE INTO weather_data (
                        city_name, country, region, state, latitude, longitude,
                        temperature, feels_like, temp_min, temp_max,
                        pressure, humidity, wind_speed, wind_direction,
                        weather_main, weather_description, cloudiness, visibility,
                        api_timestamp, data_source, run_id, quality_score
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        weather_data["city_name"],
                        weather_data["country"],
                        weather_data["region"],
                        weather_data["state"],
                        weather_data["latitude"],
                        weather_data["longitude"],
                        weather_data["temperature"],
                        weather_data["feels_like"],
                        weather_data["temp_min"],
                        weather_data["temp_max"],
                        weather_data["pressure"],
                        weather_data["humidity"],
                        weather_data["wind_speed"],
                        weather_data["wind_direction"],
                        weather_data["weather_main"],
                        weather_data["weather_description"],
                        weather_data["cloudiness"],
                        weather_data["visibility"],
                        weather_data["api_timestamp"],
                        weather_data.get("data_source", self.config.DATA_SOURCE_NAME),
                        effective_run_id,
                        quality.quality_score,
                    ),
                )
                if cursor.rowcount > 0:
                    self.stats["records_inserted"] += 1
                    return True
        except Exception as exc:
            self._log_error(
                f"Erro ao salvar dados Silver de {weather_data.get('city_name')}: {exc}"
            )
        return False

    def collect_all_cities(self, sleep_between_calls: bool = True) -> List[Dict[str, Any]]:
        """Executa carga completa Medallion das 27 capitais com linhagem registrada."""
        self.setup_database()
        run_id = self.governance.start_run(
            pipeline_name="weather_capitals_etl",
            data_source=self.config.DATA_SOURCE_NAME,
        )
        self.stats = {
            "run_id": run_id,
            "api_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "records_inserted": 0,
            "records_quarantined": 0,
            "quality_score_avg": 0.0,
        }

        print("🌤️  COLETANDO DADOS METEOROLÓGICOS (MEDALLION + DATA QUALITY)")
        print("=" * 62)

        start_ts = time.time()
        collected_data: List[Dict[str, Any]] = []
        quality_scores: List[float] = []
        extracted_count = 0
        total_cities = len(self.config.CITIES_WITH_IDS)
        progress = ProgressIndicator(total_cities, "Coletando dados")

        for idx, (city_name, _city_info) in enumerate(
            self.config.CITIES_WITH_IDS.items(), start=1
        ):
            city_query = f"{city_name},BR"
            try:
                fetched = self.fetch_weather_data(city_query, run_id=run_id)
                if fetched is not None:
                    raw_payload, record = fetched
                    extracted_count += 1
                    self.save_bronze(run_id, city_query, raw_payload)
                    q_res = self.validator.validate_record(record)
                    quality_scores.append(q_res.quality_score)

                    if self.save_weather_data(record, run_id=run_id):
                        collected_data.append(record)
                        progress.update(1, f"{city_name} ✅")
                    else:
                        progress.update(1, f"{city_name} ⚠️ quarentena")
                else:
                    progress.update(1, f"{city_name} ❌")
            except Exception as exc:
                progress.update(1, f"{city_name} ❌")
                self._log_error(f"Erro ao coletar {city_name}: {exc}")

            if sleep_between_calls and idx < total_cities:
                time.sleep(self.config.API_RATE_LIMIT)

        duration_ms = int((time.time() - start_ts) * 1000)
        avg_score = (
            round(sum(quality_scores) / len(quality_scores), 2)
            if quality_scores
            else 0.0
        )
        self.stats["quality_score_avg"] = avg_score

        if collected_data and self.stats["records_quarantined"] == 0 and self.stats["failed_calls"] == 0:
            run_status = "SUCCESS"
        elif collected_data:
            run_status = "PARTIAL_SUCCESS"
        else:
            run_status = "FAILED"

        self.governance.finish_run(
            run_id,
            duration_ms=duration_ms,
            api_calls_total=self.stats["api_calls"],
            api_calls_failed=self.stats["failed_calls"],
            records_extracted=extracted_count,
            records_valid=len(collected_data),
            records_quarantined=self.stats["records_quarantined"],
            quality_score_avg=avg_score,
            status=run_status,
        )

        progress.complete(
            f"Coleta concluída: {len(collected_data)}/{total_cities} válidas | "
            f"Quarentena: {self.stats['records_quarantined']} | Score: {avg_score:.1f}%"
        )
        self._log_info(
            f"[ETL_RUN={run_id}] status={run_status} valid={len(collected_data)} "
            f"quarantined={self.stats['records_quarantined']} score={avg_score:.1f}% "
            f"duration_ms={duration_ms}"
        )
        return collected_data
