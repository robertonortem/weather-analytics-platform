"""
Motor de análise estatística (camada Gold) e visualização executiva.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from .database import DatabaseManager, initialize_medallion_schema


class WeatherAnalytics:
    """Executa análises estatísticas sobre as camadas Silver e Gold."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)

    def generate_analysis(self) -> Dict[str, Any]:
        """Gera resumo analítico usando Views Gold e estatísticas recentes."""
        try:
            initialize_medallion_schema(self.db_path)
            with DatabaseManager(self.db_path) as cursor:
                cursor.execute("SELECT COUNT(*) FROM weather_data")
                total_records = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(DISTINCT city_name) FROM weather_data")
                unique_cities = cursor.fetchone()[0]

                # Prioriza última hora; fallback para camada Gold (última leitura por cidade)
                cursor.execute(
                    """
                    SELECT AVG(temperature), MIN(temperature), MAX(temperature),
                           AVG(humidity), AVG(pressure), AVG(COALESCE(quality_score, 100.0))
                    FROM vw_gold_city_latest
                    """
                )
                stats = cursor.fetchone()

                cursor.execute(
                    """
                    SELECT city_name, temperature, weather_description, region
                    FROM vw_gold_city_latest
                    ORDER BY temperature DESC
                    LIMIT 5
                    """
                )
                hottest_cities = [tuple(r) for r in cursor.fetchall()]

                cursor.execute(
                    """
                    SELECT region, avg_temperature, cities_covered
                    FROM vw_gold_regional_summary
                    ORDER BY avg_temperature DESC
                    """
                )
                regional_analysis = [tuple(r) for r in cursor.fetchall()]

                return {
                    "total_records": total_records,
                    "unique_cities": unique_cities,
                    "avg_temperature": round(stats[0], 1) if stats and stats[0] is not None else 0.0,
                    "min_temperature": stats[1] if stats else None,
                    "max_temperature": stats[2] if stats else None,
                    "avg_humidity": round(stats[3], 1) if stats and stats[3] is not None else 0.0,
                    "avg_pressure": round(stats[4], 1) if stats and stats[4] is not None else 0.0,
                    "avg_quality_score": round(stats[5], 2) if stats and stats[5] is not None else 100.0,
                    "hottest_cities": hottest_cities,
                    "regional_analysis": regional_analysis,
                }
        except Exception as exc:
            print(f"❌ Erro na análise: {exc}")
            return {}


class WeatherVisualization:
    """Exibição de dashboards executivos e relatórios de governança no terminal."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)

    def display_executive_dashboard(self, analysis: Dict[str, Any]) -> None:
        print("\n" + "═" * 88)
        print("📊   WEATHER ANALYTICS PLATFORM — DASHBOARD EXECUTIVO (CAMADA GOLD)")
        print("═" * 88)
        print("     Arquitetura Medallion (Bronze/Silver/Gold) · Data Quality · Governança")
        print("─" * 88)

        print(f"📊  Total de Registros (Silver): {analysis.get('total_records', 0)}")
        print(f"🏙️  Capitais Monitoradas:        {analysis.get('unique_cities', 0)}")
        print(f"🌡️  Temperatura Média (Gold):    {analysis.get('avg_temperature', 0)}°C")
        print(f"💧  Umidade Média:               {analysis.get('avg_humidity', 0)}%")
        print(f"🌬️  Pressão Média:               {analysis.get('avg_pressure', 0)} hPa")
        print(f"✅  Score Médio de Qualidade:    {analysis.get('avg_quality_score', 100.0)}%")

        if analysis.get("hottest_cities"):
            print("\n🔹 TOP 5 CAPITAIS MAIS QUENTES (ÚLTIMA LEITURA GOLD)")
            print("─" * 56)
            for i, (city, temp, desc, region) in enumerate(analysis["hottest_cities"], 1):
                print(f"   {i}. {city} ({region}): {temp}°C — {desc}")

        if analysis.get("regional_analysis"):
            print("\n🔹 RESUMO REGIONAL (VIEW GOLD)")
            print("─" * 56)
            for region, avg_temp, count in analysis["regional_analysis"]:
                print(f"   🌍 {region}: {avg_temp:.1f}°C ({count} capitais)")

        print("═" * 88)

    def display_governance_report(
        self,
        kpis: Dict[str, Any],
        audit: Dict[str, Any],
        catalog_check: Dict[str, Any],
    ) -> None:
        print("\n" + "═" * 88)
        print("🛡️   RELATÓRIO DE GOVERNANÇA, QUALIDADE E LINHAGEM DE DADOS")
        print("═" * 88)
        print(f"📦  Bronze (Raw JSON):          {kpis.get('bronze_total_records', 0)} registros")
        print(f"✨  Silver (Validados):         {kpis.get('silver_total_records', 0)} registros ({kpis.get('silver_unique_cities', 0)} capitais)")
        print(f"🚧  Quarentena (Inconsist.):    {kpis.get('quarantine_total_records', 0)} registros")
        print(f"🧭  Regiões 'Unknown' (Silver): {kpis.get('silver_unknown_region_count', 0)}")
        print(f"📈  Score Médio de Qualidade:   {kpis.get('silver_avg_quality_score', 100.0)}%")
        print(f"🕒  Última Ingestão Silver:     {kpis.get('last_silver_ingestion_at') or 'N/A'}")
        print(f"🔗  Execuções Rastreadas:       {kpis.get('tracked_etl_runs', 0)}")

        print("\n🔹 AUDITORIA DE CONTRATO DE DADOS (AMOSTRA RECENTE)")
        print("─" * 56)
        print(
            f"   Auditados: {audit['records_audited']} | "
            f"Aprovados: {audit['records_passed']} ({audit['pass_rate_pct']}%) | "
            f"Score médio: {audit['avg_quality_score']}%"
        )
        if audit.get("rule_violations"):
            for rule, qty in audit["rule_violations"].items():
                print(f"   ⚠️  {rule}: {qty} ocorrência(s)")

        print("\n🔹 CONFORMIDADE DO CATÁLOGO DE DADOS (governance/data_catalog.yaml)")
        print("─" * 56)
        status = "✅ CONFORME" if catalog_check["is_compliant"] else "❌ DIVERGENTE"
        print(
            f"   Status: {status} | Versão: {catalog_check.get('catalog_version')} | "
            f"Ativos validados: {catalog_check['db_objects_matched']}/{catalog_check['catalog_assets_count']}"
        )
        print("═" * 88)
