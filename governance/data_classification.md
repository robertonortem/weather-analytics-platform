# Classificação de Dados, Segurança e Conformidade LGPD

Este documento estabelece a política de classificação dos ativos de dados e artefatos operacionais da **Weather Analytics Platform**, alinhada às boas práticas de Segurança da Informação e à **LGPD (Lei nº 13.709/2018)**.

## Matriz de Classificação de Ativos

| Ativo / Artefato | Classificação | Dados Pessoais (LGPD)? | Controles de Segurança Aplicados | Política de Retenção |
|---|---|---|---|---|
| `weather_raw_bronze` | **Público** | Não | Imutabilidade lógica + controle de integridade transacional SQLite | 90 dias |
| `weather_data` (Silver) | **Público** | Não | Validação de contrato (Data Quality Gate) + chave única + linhagem `run_id` | 3 anos |
| `vw_gold_*` (Gold) | **Público** | Não | Camada somente-leitura derivada exclusivamente de registros Silver aprovados | Dinâmica (View) |
| `weather_quarantine` | **Interno** | Não | Acesso restrito a análise técnica/engenharia para remediação de falhas | 180 dias |
| `etl_runs` / `logs/*.log` | **Interno** | Não | Proibição estrita de logar credenciais/API keys em texto claro | 2 anos |
| `temp_api_key.enc` / `crypto_salt.bin` | **Confidencial / Restrito** | Não (Credencial de sistema) | Criptografia **Fernet (AES-128-CBC + HMAC-SHA256)**, derivação **PBKDF2 (100k iterações)** vinculada ao host e exclusão obrigatória no `.gitignore` | Temporário / sessão local |

## Princípios de Privacidade e Segurança Aplicados
1. **Minimização de Dados:** nenhum dado pessoal identificável (PII) é coletado, processado ou armazenado pelo pipeline.
2. **Proteção de Credenciais em Repouso:** chaves de API nunca são versionadas em código-fonte nem gravadas em texto plano; o cofre local vincula a chave ao *fingerprint* do host.
3. **Auditabilidade:** todas as execuções, falhas de API e desvios de qualidade ficam registrados em `etl_runs`, `weather_quarantine` e `logs/weather_analytics.log`.
