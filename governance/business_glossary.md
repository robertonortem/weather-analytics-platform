# Glossário de Negócios — Weather Analytics Platform

Este glossário padroniza definições técnicas e de negócio para garantir que relatórios executivos, pipelines ETL e indicadores de governança utilizem a mesma semântica.

| Termo | Domínio | Definição Oficial | Regra / Fórmula |
|---|---|---|---|
| **Capital Monitorada** | Geografia | Uma das 27 capitais brasileiras (26 estados + DF) cadastradas no dicionário canônico (`Config.CITIES_WITH_IDS`). | Mapeamento normalizado sem acento/caixa para evitar `region = 'Unknown'`. |
| **Camada Bronze** | Arquitetura | Persistência imutável do payload JSON bruto recebido da API externa (`weather_raw_bronze`). | 100% dos retornos HTTP 200 são gravados antes de qualquer filtro. |
| **Camada Silver** | Arquitetura | Dados tratados, enriquecidos com UF/macrorregião IBGE e aprovados no Data Quality Gate (`weather_data`). | Chave natural única: `(city_name, api_timestamp)`. |
| **Camada Gold** | Analytics | Views SQL otimizadas para consumo executivo e painéis de governança (`vw_gold_*`, `vw_governance_*`). | Sempre derivada exclusivamente de registros aprovados na camada Silver. |
| **Data Quality Score** | Qualidade | Percentual de regras de contrato de dados atendidas por um registro ou execução. | `(regras_aprovadas / total_regras) × 100` (meta operacional: `>= 98%`). |
| **Quarentena de Dados** | Qualidade | Repositório isolado (`weather_quarantine`) para registros que violam regras de completude, domínio ou consistência. | Impede contaminação de médias e KPIs executivos sem perder rastreabilidade. |
| **Run ID (Linhagem)** | Observabilidade | Identificador UUID v4 atribuído a cada ciclo do pipeline ETL e propagado para Bronze, Silver e Quarentena. | Permite rastrear ponta a ponta cada registro até sua execução e payload original. |
| **Margem de Segurança de Cota (FinOps)** | Operações | Limite operacional de 80% da cota diária gratuita (800 de 1.000 chamadas/dia) aplicado pelo `SchedulerManager`. | Evita bloqueio da API externa e gastos inesperados em planos pagos. |
