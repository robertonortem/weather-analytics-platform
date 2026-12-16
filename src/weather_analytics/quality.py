"""
Motor de Qualidade de Dados (Data Quality Gate).

Aplica regras explícitas nas dimensões de Completude, Validade de Domínio,
Consistência Física e Conformidade Geográfica antes da promoção Bronze -> Silver.
Registros reprovados são encaminhados para a tabela de quarentena com rastreio
das regras violadas.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List


VALID_BRAZIL_REGIONS = {"Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"}


@dataclass
class QualityResult:
    """Resultado estruturado da avaliação de qualidade de um registro."""

    is_valid: bool
    quality_score: float
    failed_rules: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class DataQualityValidator:
    """Validador de contrato de dados meteorológicos (Data Quality Gate)."""

    # Limites físicos realistas para capitais brasileiras
    MIN_TEMP_C = -20.0
    MAX_TEMP_C = 55.0
    MIN_PRESSURE_HPA = 870.0
    MAX_PRESSURE_HPA = 1085.0
    MIN_HUMIDITY_PCT = 0
    MAX_HUMIDITY_PCT = 100
    MAX_WIND_SPEED_MS = 120.0

    # Bounding box aproximado do território brasileiro
    BRAZIL_LAT_MIN = -34.0
    BRAZIL_LAT_MAX = 6.0
    BRAZIL_LON_MIN = -74.5
    BRAZIL_LON_MAX = -32.0

    REQUIRED_FIELDS = (
        "city_name",
        "country",
        "temperature",
        "feels_like",
        "pressure",
        "humidity",
        "weather_main",
        "weather_description",
        "api_timestamp",
    )

    def validate_record(self, record: Dict[str, Any]) -> QualityResult:
        """Avalia um registro contra todas as regras de qualidade definidas."""
        failed: List[str] = []
        warnings: List[str] = []
        total_checks = 0

        # 1. Completude de campos obrigatórios
        total_checks += 1
        missing = [
            f for f in self.REQUIRED_FIELDS
            if record.get(f) is None or (isinstance(record.get(f), str) and not record[f].strip())
        ]
        if missing:
            failed.append(f"completeness:missing_required({','.join(missing)})")

        # 2. Validade de temperatura
        total_checks += 1
        temp = record.get("temperature")
        if temp is None or not isinstance(temp, (int, float)) or not (
            self.MIN_TEMP_C <= float(temp) <= self.MAX_TEMP_C
        ):
            failed.append(f"validity:temperature_out_of_range({temp})")

        # 3. Consistência térmica (temp_min <= temperature <= temp_max)
        total_checks += 1
        t_min = record.get("temp_min")
        t_max = record.get("temp_max")
        if (
            isinstance(temp, (int, float))
            and isinstance(t_min, (int, float))
            and isinstance(t_max, (int, float))
        ):
            if t_min > t_max + 0.01:
                failed.append(f"consistency:temp_min_gt_temp_max({t_min}>{t_max})")
            elif temp < t_min - 1.0 or temp > t_max + 1.0:
                warnings.append("consistency:temperature_outside_min_max_band")

        # 4. Validade de umidade (0% a 100%)
        total_checks += 1
        humidity = record.get("humidity")
        if humidity is None or not isinstance(humidity, (int, float)) or not (
            self.MIN_HUMIDITY_PCT <= float(humidity) <= self.MAX_HUMIDITY_PCT
        ):
            failed.append(f"validity:humidity_out_of_range({humidity})")

        # 5. Validade de pressão atmosférica
        total_checks += 1
        pressure = record.get("pressure")
        if pressure is None or not isinstance(pressure, (int, float)) or not (
            self.MIN_PRESSURE_HPA <= float(pressure) <= self.MAX_PRESSURE_HPA
        ):
            failed.append(f"validity:pressure_out_of_range({pressure})")

        # 6. Validade de vento (não negativo)
        total_checks += 1
        wind_speed = record.get("wind_speed")
        if wind_speed is not None and (
            not isinstance(wind_speed, (int, float))
            or not (0.0 <= float(wind_speed) <= self.MAX_WIND_SPEED_MS)
        ):
            failed.append(f"validity:wind_speed_out_of_range({wind_speed})")

        # 7. Integridade geográfica / enriquecimento regional
        total_checks += 1
        region = record.get("region")
        if region not in VALID_BRAZIL_REGIONS:
            failed.append(f"conformity:invalid_region({region})")

        # 8. Validade de coordenadas geográficas (território brasileiro)
        total_checks += 1
        lat = record.get("latitude")
        lon = record.get("longitude")
        if lat is not None and lon is not None:
            if not (
                self.BRAZIL_LAT_MIN <= float(lat) <= self.BRAZIL_LAT_MAX
                and self.BRAZIL_LON_MIN <= float(lon) <= self.BRAZIL_LON_MAX
            ):
                failed.append(f"validity:coordinates_outside_brazil({lat},{lon})")

        # 9. Validade temporal do api_timestamp (não pode ser epoch 0)
        total_checks += 1
        ts = record.get("api_timestamp")
        if isinstance(ts, datetime):
            if ts.year < 2020:
                failed.append(f"timeliness:invalid_api_timestamp({ts.isoformat()})")
        elif isinstance(ts, str):
            if ts.startswith("1970") or ts.startswith("1969"):
                failed.append(f"timeliness:invalid_api_timestamp({ts})")

        passed = total_checks - len(failed)
        score = round(max(0.0, (passed / total_checks) * 100.0), 2)
        return QualityResult(
            is_valid=len(failed) == 0,
            quality_score=score,
            failed_rules=failed,
            warnings=warnings,
        )
