"""
Configurações centralizadas da Weather Analytics Platform.

Define endpoints, parâmetros de resiliência (retry/backoff), limites de cota
(FinOps/governança de API), caminhos de dados e cadastro canônico das
27 capitais brasileiras.
"""

from __future__ import annotations

import unicodedata
from pathlib import Path
from typing import Dict, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def normalize_text(value: str) -> str:
    """Normaliza texto removendo acentos e espaços excedentes para lookup canônico."""
    normalized = unicodedata.normalize("NFKD", value or "")
    ascii_only = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return " ".join(ascii_only.strip().lower().split())


class Config:
    """Configurações centralizadas de ingestão, resiliência, armazenamento e governança."""

    # OpenWeatherMap API
    API_BASE_URL: str = "https://api.openweathermap.org/data/2.5"
    DATA_SOURCE_NAME: str = "openweathermap_current_weather_v2.5"
    API_TIMEOUT: int = 15
    API_RATE_LIMIT: float = 0.3
    API_MAX_RETRIES: int = 3
    API_RETRY_BACKOFF_BASE: float = 1.0

    # Governança de cota / FinOps
    DAILY_LIMIT_FREE: int = 1000
    DAILY_LIMIT_CALLS_PER_CITY: int = 27
    SAFETY_MARGIN: float = 0.8

    # Caminhos padrão
    BASE_DIR: Path = PROJECT_ROOT
    DATABASE_PATH: Path = PROJECT_ROOT / "data" / "weather_data.db"
    LOG_DIR: Path = PROJECT_ROOT / "logs"
    LOG_FILE: Path = LOG_DIR / "weather_analytics.log"
    GOVERNANCE_DIR: Path = PROJECT_ROOT / "governance"
    DATA_CATALOG_PATH: Path = GOVERNANCE_DIR / "data_catalog.yaml"

    # Cadastro canônico das 27 capitais brasileiras (IDs únicos OpenWeatherMap)
    CITIES_WITH_IDS: Dict[str, Dict[str, object]] = {
        # Sudeste
        "São Paulo": {"id": 3448439, "name": "São Paulo", "country": "BR", "state": "SP", "region": "Sudeste"},
        "Rio de Janeiro": {"id": 3451190, "name": "Rio de Janeiro", "country": "BR", "state": "RJ", "region": "Sudeste"},
        "Belo Horizonte": {"id": 3470127, "name": "Belo Horizonte", "country": "BR", "state": "MG", "region": "Sudeste"},
        "Vitória": {"id": 3445026, "name": "Vitória", "country": "BR", "state": "ES", "region": "Sudeste"},
        # Sul
        "Porto Alegre": {"id": 3452925, "name": "Porto Alegre", "country": "BR", "state": "RS", "region": "Sul"},
        "Curitiba": {"id": 3464975, "name": "Curitiba", "country": "BR", "state": "PR", "region": "Sul"},
        "Florianópolis": {"id": 3463237, "name": "Florianópolis", "country": "BR", "state": "SC", "region": "Sul"},
        # Nordeste
        "Salvador": {"id": 3448433, "name": "Salvador", "country": "BR", "state": "BA", "region": "Nordeste"},
        "Recife": {"id": 3390760, "name": "Recife", "country": "BR", "state": "PE", "region": "Nordeste"},
        "Fortaleza": {"id": 3399415, "name": "Fortaleza", "country": "BR", "state": "CE", "region": "Nordeste"},
        "Natal": {"id": 3394023, "name": "Natal", "country": "BR", "state": "RN", "region": "Nordeste"},
        "João Pessoa": {"id": 3397277, "name": "João Pessoa", "country": "BR", "state": "PB", "region": "Nordeste"},
        "Maceió": {"id": 3395981, "name": "Maceió", "country": "BR", "state": "AL", "region": "Nordeste"},
        "Aracaju": {"id": 3471872, "name": "Aracaju", "country": "BR", "state": "SE", "region": "Nordeste"},
        "São Luís": {"id": 3386496, "name": "São Luís", "country": "BR", "state": "MA", "region": "Nordeste"},
        "Teresina": {"id": 3388368, "name": "Teresina", "country": "BR", "state": "PI", "region": "Nordeste"},
        # Norte
        "Manaus": {"id": 3663517, "name": "Manaus", "country": "BR", "state": "AM", "region": "Norte"},
        "Belém": {"id": 3405870, "name": "Belém", "country": "BR", "state": "PA", "region": "Norte"},
        "Porto Velho": {"id": 3662762, "name": "Porto Velho", "country": "BR", "state": "RO", "region": "Norte"},
        "Rio Branco": {"id": 3662574, "name": "Rio Branco", "country": "BR", "state": "AC", "region": "Norte"},
        "Macapá": {"id": 3396016, "name": "Macapá", "country": "BR", "state": "AP", "region": "Norte"},
        "Boa Vista": {"id": 3664980, "name": "Boa Vista", "country": "BR", "state": "RR", "region": "Norte"},
        "Palmas": {"id": 3453643, "name": "Palmas", "country": "BR", "state": "TO", "region": "Norte"},
        # Centro-Oeste
        "Brasília": {"id": 3469058, "name": "Brasília", "country": "BR", "state": "DF", "region": "Centro-Oeste"},
        "Goiânia": {"id": 3462377, "name": "Goiânia", "country": "BR", "state": "GO", "region": "Centro-Oeste"},
        "Campo Grande": {"id": 3467747, "name": "Campo Grande", "country": "BR", "state": "MS", "region": "Centro-Oeste"},
        "Cuiabá": {"id": 3465038, "name": "Cuiabá", "country": "BR", "state": "MT", "region": "Centro-Oeste"},
    }

    _CITY_INDEX: Dict[str, Dict[str, object]] = {
        normalize_text(name): meta for name, meta in CITIES_WITH_IDS.items()
    }

    @classmethod
    def resolve_city_metadata(
        cls,
        city_name: Optional[str],
        fallback_city: Optional[str] = None,
    ) -> Optional[Dict[str, object]]:
        """Resolve metadados regionais canônicos tolerando variações de acento/caixa."""
        for candidate in (city_name, fallback_city):
            if not candidate:
                continue
            key = normalize_text(candidate.split(",")[0])
            if key in cls._CITY_INDEX:
                return cls._CITY_INDEX[key]
        return None
