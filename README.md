# 🌤️ Weather Analytics Platform

[![DataOps CI](https://github.com/robertonortem/weather-analytics-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/robertonortem/weather-analytics-platform/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![Architecture](https://img.shields.io/badge/Architecture-Medallion%20(Bronze%2FSilver%2FGold)-0f5278.svg)](docs/ARCHITECTURE.md)
[![Data Governance](https://img.shields.io/badge/Governance-Catalog%20%7C%20Lineage%20%7C%20Data%20Quality-1b7f5a.svg)](governance/data_catalog.yaml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Plataforma modular de Engenharia, Arquitetura e Governança de Dados em Python + SQLite** — ingestão agendada das **27 capitais brasileiras** via REST API com **Arquitetura Medallion (Bronze / Silver / Gold)**, **Data Quality Gate com quarentena**, **linhagem de execuções**, **catálogo formal de dados**, **criptografia AES-128/PBKDF2** e **CI/CD DataOps**.

---

## 🏛️ Arquitetura Medallion & Governança de Dados

```mermaid
flowchart LR
    API["OpenWeatherMap API v2.5<br/>(27 Capitais BR)"]
    RETRY["Rate Limit +<br/>Retry / Backoff"]
    BRONZE[("Bronze<br/>weather_raw_bronze<br/>JSON Bruto")]
    DQ{"Data Quality Gate<br/>9 Regras de Contrato"}
    SILVER[("Silver<br/>weather_data<br/>Validado + run_id")]
    QUAR[("Quarentena<br/>weather_quarantine<br/>failed_rules")]
    GOLD["Camada Gold (SQL Views)<br/>city_latest · regional_summary<br/>governance_quality_kpis"]
    OBS[("Observabilidade<br/>etl_runs + logs")]

    API --> RETRY --> BRONZE --> DQ
    DQ -- "Aprovado" --> SILVER --> GOLD
    DQ -- "Reprovado" --> QUAR --> GOLD
    BRONZE -. "run_id" .-> OBS
    SILVER -. "run_id" .-> OBS
    QUAR -. "run_id" .-> OBS
```

### Pilares Implementados
- **Arquitetura Medallion (Bronze → Silver → Gold):** persistência do payload JSON bruto (`weather_raw_bronze`), camada tratada e enriquecida (`weather_data`) com migração idempotente e Views analíticas Gold (`vw_gold_city_latest`, `vw_gold_regional_summary`, `vw_governance_quality_kpis`).
- **Qualidade de Dados & Quarentena (`src/weather_analytics/quality.py`):** validação de 9 regras de contrato (completude, faixas físicas de temperatura/umidade/pressão/vento, consistência `temp_min <= temp_max`, coordenadas dentro do território brasileiro e conformidade regional IBGE) com *quality score* e roteamento de inconsistências para `weather_quarantine`.
- **Governança, Catálogo, Glossário e Linhagem (`governance/`):**
  - [Catálogo de Dados (`governance/data_catalog.yaml`)](governance/data_catalog.yaml) — validado automaticamente contra o schema SQLite nos testes de CI.
  - [Glossário de Negócios (`governance/business_glossary.md`)](governance/business_glossary.md) — definições e fórmulas oficiais de KPIs.
  - [Linhagem de Dados (`governance/data_lineage.md`)](governance/data_lineage.md) — rastreabilidade ponta a ponta via `run_id` (UUID v4) e `data_source`.
  - [Classificação de Dados e LGPD (`governance/data_classification.md`)](governance/data_classification.md) — matriz de sensibilidade, controles e política de retenção.
- **Ciclo de Vida do Dado (v2.1):** camada Bronze **append-only** (trigger SQLite bloqueia `UPDATE` no payload bruto) e **política de retenção executável** lida do catálogo (`python main.py --retention-report` para simular, `--apply-retention` para expurgar).
- **Segurança da Informação (`src/weather_analytics/security.py`):** API key via variável de ambiente `OPENWEATHER_API_KEY` ou cofre local com **Fernet (AES-128-CBC + HMAC-SHA256)** e derivação **PBKDF2-HMAC-SHA256 (100.000 iterações)** vinculada ao host — com modelo de ameaças documentado em [SECURITY.md](SECURITY.md).
- **Observabilidade, Resiliência & FinOps:** *retry* com backoff exponencial, *rate limiting*, margem de segurança de 80% sobre a cota diária da API, logging estruturado e auditoria de execuções em `etl_runs`.
- **DataOps & CI/CD (`.github/workflows/ci.yml`):** pipeline automatizado no GitHub Actions executando **Ruff** (lint), **Pytest** (testes unitários, integração Medallion, segurança e catálogo) e auditoria offline de governança a cada commit.

---

## 📁 Estrutura Modular do Projeto

```text
weather-analytics-platform/
├── .github/workflows/ci.yml            # CI/CD DataOps (Ruff + Pytest + Auditoria de Catálogo)
├── docs/ARCHITECTURE.md                # Documentação detalhada da arquitetura Medallion
├── governance/
│   ├── data_catalog.yaml               # Catálogo de ativos de dados (tabelas, views, SLAs, owners)
│   ├── business_glossary.md            # Glossário de negócios e fórmulas de KPIs
│   ├── data_lineage.md                 # Linhagem ponta a ponta (Mermaid)
│   └── data_classification.md          # Matriz de classificação e conformidade LGPD
├── src/weather_analytics/
│   ├── config.py                       # Configurações, limites FinOps e cadastro canônico das 27 capitais
│   ├── database.py                     # Transações SQLite, migração idempotente e Views Gold
│   ├── quality.py                      # Data Quality Gate (9 regras + score + diagnóstico)
│   ├── governance.py                   # Linhagem (etl_runs), auditoria Silver, catálogo e retenção
│   ├── etl.py                          # Pipeline ETL com retry/backoff, Bronze, Silver e Quarentena
│   ├── analytics.py                    # Motor analítico Gold e dashboards executivos CLI
│   ├── security.py                     # Criptografia Fernet (AES-128/PBKDF2) e cofre de API keys
│   ├── observability.py                # Logging estruturado e indicadores de progresso
│   ├── scheduler.py                    # Agendamento com governança de cota diária
│   ├── platform.py                     # Orquestrador principal
│   └── cli.py                          # Menu interativo completo
├── tests/                              # Suíte Pytest (Qualidade, Medallion ETL, Ciclo de Vida, Segurança e Catálogo)
├── main.py                             # Entrypoint CLI (interativo + modo auditoria/dashboard offline)
├── pyproject.toml                      # Configuração de empacotamento, pytest e ruff
└── requirements.txt                    # Dependências de produção
```

---

## ⚡ Execução Rápida

### 1. Clonar e instalar dependências
```bash
git clone https://github.com/robertonortem/weather-analytics-platform.git
cd weather-analytics-platform
pip install -r requirements-dev.txt
```

### 2. Executar sem precisar de API key (modo auditoria e dashboard Gold)
```bash
# Auditoria de Governança, Qualidade de Dados e conformidade do Catálogo YAML vs. SQLite
python main.py --governance-report

# Dashboard Executivo a partir das Views Gold
python main.py --dashboard

# Ciclo de vida: simula a política de retenção declarada no catálogo (nada é apagado)
python main.py --retention-report
```

### 3. Executar a suíte de testes e lint (DataOps)
```bash
ruff check src tests main.py
pytest
```

### 4. Executar o menu interativo completo (com coleta em tempo real)
```bash
# Opcional: defina sua chave gratuita da OpenWeatherMap
export OPENWEATHER_API_KEY="sua_api_key"
python main.py
```

---

## 👨‍💻 Autor

**Roberto Carlos da Silva** — Arquitetura, Engenharia e Governança de Dados  
- LinkedIn: [linkedin.com/in/roberto-cs](https://www.linkedin.com/in/roberto-cs)  
- GitHub: [github.com/robertonortem](https://github.com/robertonortem)
