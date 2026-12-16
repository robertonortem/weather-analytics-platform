"""Testes de Governança: conformidade do Catálogo de Dados e integridade do cadastro canônico."""

from weather_analytics.config import Config
from weather_analytics.governance import GovernanceService


def test_all_27_brazilian_capitals_have_unique_ids():
    assert len(Config.CITIES_WITH_IDS) == 27
    ids = [meta["id"] for meta in Config.CITIES_WITH_IDS.values()]
    assert len(set(ids)) == 27, "Cada capital brasileira deve possuir ID único na API"


def test_data_catalog_matches_sqlite_medallion_schema(tmp_path):
    db_path = tmp_path / "catalog_check.db"
    gov = GovernanceService(db_path=db_path)
    result = gov.validate_catalog_against_db()

    assert result["is_compliant"] is True
    assert result["missing_assets"] == []
    assert result["catalog_assets_count"] >= 7
