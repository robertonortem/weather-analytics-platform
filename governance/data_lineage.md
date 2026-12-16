# Linhagem de Dados (Data Lineage) — Weather Analytics Platform

O diagrama abaixo descreve o fluxo ponta a ponta dos dados — da extração na API externa até o consumo nas Views Gold e nos relatórios de Governança — rastreado pelo campo `run_id`.

```mermaid
flowchart LR
    API["OpenWeatherMap REST API v2.5<br/>(27 Capitais BR)"]
    RETRY["HTTP Client<br/>Rate Limit + Retry/Backoff"]
    BRONZE[("Bronze<br/>weather_raw_bronze<br/>(JSON Bruto + run_id)")]
    TRANSFORM["Transformação &<br/>Enriquecimento Canônico<br/>(UF / Macrorregião IBGE)"]
    DQ{"Data Quality Gate<br/>9 Regras de Contrato"}
    SILVER[("Silver<br/>weather_data<br/>(Validado + quality_score)")]
    QUAR[("Quarentena<br/>weather_quarantine<br/>(failed_rules + raw_record)")]
    RUNS[("Observabilidade<br/>etl_runs<br/>(duração, cotas, score)")]
    GOLD1["Gold View<br/>vw_gold_city_latest"]
    GOLD2["Gold View<br/>vw_gold_regional_summary"]
    GOLD3["Governance View<br/>vw_governance_quality_kpis"]

    API --> RETRY --> BRONZE --> TRANSFORM --> DQ
    DQ -- "Aprovado (100%)" --> SILVER
    DQ -- "Reprovado" --> QUAR
    BRONZE -. "run_id" .-> RUNS
    SILVER -. "run_id" .-> RUNS
    QUAR -. "run_id" .-> RUNS
    SILVER --> GOLD1
    SILVER --> GOLD2
    BRONZE --> GOLD3
    SILVER --> GOLD3
    QUAR --> GOLD3
    RUNS --> GOLD3
```

## Rastreabilidade Técnica (Colunas de Linhagem)
- **`run_id`**: UUID v4 gerado em `GovernanceService.start_run()` e gravado em `etl_runs`, `weather_raw_bronze`, `weather_data` e `weather_quarantine`.
- **`data_source`**: identificador versionado da fonte (`openweathermap_current_weather_v2.5`).
- **`api_timestamp` vs. `collected_at`**: separa o horário da medição na fonte externa do horário efetivo de ingestão na plataforma (controle de *freshness* / latência).
- **`quality_score` / `failed_rules`**: registra objetivamente o resultado do Data Quality Gate para auditoria posterior.
