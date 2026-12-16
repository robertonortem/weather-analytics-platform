#!/usr/bin/env python3
"""
Entrypoint da Weather Analytics Platform (v2.1 — Medallion & Data Governance).

Uso:
  python main.py                     # Menu interativo completo
  python main.py --governance-report # Auditoria de qualidade, linhagem e catálogo (offline)
  python main.py --retention-report  # Simula a política de retenção do catálogo (dry-run)
  python main.py --apply-retention   # Aplica o expurgo de registros vencidos
  python main.py --dashboard         # Dashboard executivo da camada Gold (offline)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from weather_analytics.analytics import WeatherAnalytics, WeatherVisualization  # noqa: E402
from weather_analytics.cli import InteractiveMenu  # noqa: E402
from weather_analytics.config import Config  # noqa: E402
from weather_analytics.governance import GovernanceService  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Weather Analytics Platform — ETL Medallion, Governança e Analytics"
    )
    parser.add_argument(
        "--governance-report",
        action="store_true",
        help="Executa auditoria de Governança, Data Quality e conformidade do Catálogo.",
    )
    parser.add_argument(
        "--dashboard",
        action="store_true",
        help="Exibe o Dashboard Executivo a partir da camada Gold sem novas chamadas de API.",
    )
    parser.add_argument(
        "--retention-report",
        action="store_true",
        help="Simula a política de retenção do catálogo (dry-run, nada é apagado).",
    )
    parser.add_argument(
        "--apply-retention",
        action="store_true",
        help="Aplica a política de retenção do catálogo, expurgando registros vencidos.",
    )
    return parser.parse_args(argv)


def _ensure_utf8_output() -> None:
    """Evita UnicodeEncodeError em consoles Windows (cp1252) ao imprimir emojis/box chars."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> bool:
    _ensure_utf8_output()
    args = parse_args(argv)
    config = Config()

    if args.governance_report:
        gov = GovernanceService(db_path=config.DATABASE_PATH)
        viz = WeatherVisualization(config.DATABASE_PATH)
        kpis = gov.get_governance_kpis()
        audit = gov.audit_silver_dataset()
        catalog = gov.validate_catalog_against_db()
        viz.display_governance_report(kpis, audit, catalog)
        return catalog["is_compliant"]

    if args.retention_report or args.apply_retention:
        gov = GovernanceService(db_path=config.DATABASE_PATH)
        result = gov.apply_retention(dry_run=not args.apply_retention)
        mode = "SIMULAÇÃO (dry-run)" if result["dry_run"] else "EXPURGO APLICADO"
        print(f"🗂️  Política de retenção — {mode}")
        for table, info in result["tables"].items():
            print(f"  - {table}: {info['eligible']} registro(s) além de {info['retention_days']} dias")
        print(f"  Total elegível: {result['total_eligible']}")
        return True

    if args.dashboard:
        analytics = WeatherAnalytics(config.DATABASE_PATH)
        viz = WeatherVisualization(config.DATABASE_PATH)
        data = analytics.generate_analysis()
        if not data:
            return False
        viz.display_executive_dashboard(data)
        return True

    try:
        menu = InteractiveMenu()
        return menu.run()
    except KeyboardInterrupt:
        print("\n⏹️  Execução cancelada pelo usuário.")
        return False


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
