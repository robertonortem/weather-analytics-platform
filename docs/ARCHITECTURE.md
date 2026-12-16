# 🏗️ Arquitetura — Weather Analytics Platform (v2.0)

## Visão Geral

A versão 2.0 evolui a plataforma para uma **Arquitetura Medallion (Bronze, Silver e Gold)** em Python modular (`src/weather_analytics/`) + SQLite, incorporando controles nativos de **Governança de Dados**, **Qualidade de Dados (Data Quality Gate + Quarentena)**, **Linhagem de Execuções (`etl_runs`)**, **Observabilidade/FinOps** e **CI/CD DataOps**.

---

## Camadas de Dados (Medallion Architecture)

| Camada | Objeto SQLite | Responsabilidade | Governança & Controles |
|---|---|---|---|
| **Bronze** | `weather_raw_bronze` | Persistência imutável do payload JSON bruto da API OpenWeatherMap | `run_id`, `data_source`, `http_status`, `ingested_at` |
| **Silver** | `weather_data` | Base limpa, padronizada e enriquecida com UF/macrorregião canônica (IBGE) | Data Quality Gate (9 regras), chave natural única `(city_name, api_timestamp)`, `quality_score`, `run_id` |
| **Quarentena** | `weather_quarantine` | Isolamento de registros reprovados no contrato de dados | `failed_rules`, `quality_score`, `raw_record`, `run_id` |
| **Observabilidade** | `etl_runs` | Auditoria e linhagem por ciclo do pipeline ETL | `run_id` (UUID v4), `duration_ms`, `api_calls_total`, `records_valid`, `records_quarantined`, `quality_score_avg`, `status` |
| **Gold** | `vw_gold_city_latest`<br/>`vw_gold_regional_summary`<br/>`vw_governance_quality_kpis` | Views analíticas prontas para consumo executivo e monitoramento de governança | Derivadas exclusivamente de registros Silver válidos |

---

## Componentes Modulares (`src/weather_analytics/`)

1. **`config.py`:** configurações centralizadas, parâmetros de retry/backoff, margem de segurança de cota diária (80% FinOps) e cadastro canônico das 27 capitais com normalização textual (tolerante a acentos/caixa).
2. **`database.py`:** `DatabaseManager` transacional (commit/rollback automático) e `initialize_medallion_schema()`, com migração idempotente que preserva bancos v1 legados.
3. **`quality.py`:** `DataQualityValidator` aplicando 9 regras de contrato (completude, domínio físico, consistência térmica, geografia Brasil e validade temporal) e calculando `quality_score`.
4. **`governance.py`:** `GovernanceService` para abertura/fechamento de `etl_runs`, auditoria da camada Silver e validação automática de aderência entre `governance/data_catalog.yaml` e o banco SQLite.
5. **`etl.py`:** `WeatherETL` com cliente HTTP resiliente (*retry* com backoff exponencial + *rate limiting*), gravação Bronze, passagem obrigatória pelo Data Quality Gate e roteamento Silver/Quarentena.
6. **`security.py`:** `SecureCrypto` (Fernet AES-128-CBC + HMAC-SHA256 com PBKDF2 100k iterações) e `APIKeyManager` com validação de fingerprint local.
7. **`analytics.py` / `cli.py` / `scheduler.py` / `platform.py`:** consumo das Views Gold, agendamento respeitando cota diária e interface CLI interativa + comandos offline (`--governance-report`, `--dashboard`).

---

## Artefatos Formais de Governança

- [Catálogo de Dados](../governance/data_catalog.yaml)
- [Glossário de Negócios](../governance/business_glossary.md)
- [Linhagem de Dados](../governance/data_lineage.md)
- [Classificação de Dados e LGPD](../governance/data_classification.md)
- [Política de Segurança](../SECURITY.md)
