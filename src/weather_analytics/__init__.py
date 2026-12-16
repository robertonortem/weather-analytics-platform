"""Weather Analytics Platform — Arquitetura Medallion, Governança e Qualidade de Dados."""

from .analytics import WeatherAnalytics, WeatherVisualization
from .config import Config
from .database import DatabaseManager, initialize_medallion_schema
from .etl import WeatherETL
from .governance import GovernanceService
from .observability import LoggerManager, ProgressIndicator
from .platform import WeatherAnalyticsPlatform
from .quality import DataQualityValidator, QualityResult
from .scheduler import SchedulerManager
from .security import APIKeyManager, SecureCrypto

__version__ = "2.0.0"

__all__ = [
    "APIKeyManager",
    "Config",
    "DataQualityValidator",
    "DatabaseManager",
    "GovernanceService",
    "LoggerManager",
    "ProgressIndicator",
    "QualityResult",
    "SchedulerManager",
    "SecureCrypto",
    "WeatherAnalytics",
    "WeatherAnalyticsPlatform",
    "WeatherETL",
    "WeatherVisualization",
    "initialize_medallion_schema",
]
