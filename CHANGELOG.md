# 📋 Changelog - Weather Analytics Platform

Todas as mudanças notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/),
e este projeto adere ao [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [2.1.0] - 2026-12-16

### ✨ Adicionado
- **Imutabilidade da camada Bronze**: trigger `trg_bronze_immutable` torna `weather_raw_bronze` *append-only* (bloqueia `UPDATE`).
- **Política de retenção executável**: `GovernanceService.apply_retention()` aplica os prazos de `retention_policy` do catálogo, com modo simulação (`--retention-report`) e expurgo (`--apply-retention`); execuções `RUNNING` nunca são expurgadas.
- Testes de ciclo de vida (`tests/test_lifecycle.py`) e etapa de simulação de retenção no CI.

### 🐛 Corrigido
- `UnicodeEncodeError` da CLI em consoles Windows (cp1252) ao redirecionar a saída dos relatórios.
- `SECURITY.md`: removida referência incorreta à RFC 7539 (ChaCha20-Poly1305 — o Fernet usa AES-128-CBC + HMAC-SHA256) e adicionado modelo de ameaças explícito.

### 🗑️ Removido
- `PROJETO_PORTFOLIO.md` (descrição da v1.0 desatualizada e com URL de clone incorreta; o README é a fonte única).

## [2.0.0] - 2026-12-16

### ✨ Adicionado
- **Modularização (`src/weather_analytics/`)**: refatoração do monólito `main.py` em módulos coesos (`config`, `database`, `quality`, `governance`, `etl`, `analytics`, `security`, `observability`, `scheduler`, `platform`, `cli`) preservando `main.py` como entrypoint CLI com novos modos offline (`--governance-report` e `--dashboard`).
- **Arquitetura Medallion (Bronze / Silver / Gold)**: tabelas `weather_raw_bronze`, `weather_data` (migração idempotente), `weather_quarantine`, `etl_runs` e Views Gold (`vw_gold_city_latest`, `vw_gold_regional_summary`, `vw_governance_quality_kpis`).
- **Data Quality Gate**: 9 regras de contrato de dados (`DataQualityValidator`) com cálculo de *quality score* e roteamento de registros inconsistentes para quarentena.
- **Artefatos de Governança (`governance/`)**: `data_catalog.yaml`, `business_glossary.md`, `data_lineage.md` e `data_classification.md` (matriz LGPD).
- **DataOps CI/CD**: suíte `pytest` em `tests/` e pipeline GitHub Actions (`.github/workflows/ci.yml`) com `ruff`, testes e validação do catálogo.

### 🐛 Corrigido
- ID duplicado de Manaus em `Config.CITIES_WITH_IDS` (`3394023` → `3663517`).
- Enriquecimento regional com normalização de acentos/caixa para eliminar falsos `'Unknown'`.
- Proteção contra `logger_manager=None` no `WeatherETL`.
- Implementação de *retry* real com backoff exponencial e remoção de defaults silenciosos `0.0` em campos numéricos ausentes.
- URL de clone no `README.md` corrigida para `github.com/robertonortem/weather-analytics-platform`.

## [1.0.0] - 2025-01-24

### ✨ Adicionado
- **Sistema ETL Completo**: Pipeline de extração, transformação e carregamento de dados meteorológicos
- **Coleta de Dados**: Integração com API OpenWeatherMap para 27 capitais brasileiras
- **Banco de Dados SQLite**: Armazenamento estruturado com índices otimizados
- **Análise Estatística**: Motor de análise com estatísticas regionais e comparativas
- **Visualização de Dados**: Dashboards executivos com ASCII art profissional
- **Sistema de Agendamento**: Coletas automáticas com controle de limites de API
- **Interface Interativa**: Menu completo com 8 funcionalidades principais
- **Sistema de Logging**: Logs estruturados com consulta estática e filtros
- **Criptografia de API Keys**: Proteção avançada com Fernet e fingerprint do sistema
- **Gerenciamento de API Keys**: Armazenamento temporário criptografado
- **Indicadores de Progresso**: Barras de progresso para operações longas
- **Controle de Limites**: Respeito aos limites da API com margem de segurança
- **Tratamento de Erros**: Sistema robusto de tratamento de exceções
- **Documentação Completa**: README, manual de uso, arquitetura e segurança

### 🔧 Técnico
- **Arquitetura Modular**: Separação clara de responsabilidades
- **Type Hints**: Tipagem completa em Python
- **Docstrings**: Documentação inline completa
- **Context Managers**: Gerenciamento seguro de recursos
- **Threading**: Execução em background para scheduler
- **Rate Limiting**: Controle de frequência de chamadas à API
- **Validação de Dados**: Verificação de integridade dos dados
- **Cleanup Automático**: Limpeza de recursos ao finalizar

### 📊 Funcionalidades
- **Coleta Manual**: Execução sob demanda de análise completa
- **Relatórios Atuais**: Visualização de dados recentes
- **Relatórios Históricos**: Análise de dados históricos do banco
- **Configuração de API**: Gerenciamento de chaves de API
- **Agendamento**: Configuração de coletas automáticas
- **Consulta de Logs**: Visualização de logs com filtros
- **Gerenciamento de Chaves**: Controle de API keys temporárias
- **Informações do Sistema**: Detalhes técnicos e capacidades

### 🛡️ Segurança
- **Criptografia Fernet**: Proteção de API keys com AES-128 + HMAC-SHA256
- **Fingerprint do Sistema**: Chaves só funcionam no sistema de origem
- **PBKDF2**: Derivação de chaves com 100.000 iterações
- **Salt Único**: Proteção contra ataques de dicionário
- **Limpeza Segura**: Remoção segura de arquivos sensíveis

### 📚 Documentação
- **README.md**: Documentação principal com instalação e uso
- **MANUAL_USO.md**: Manual detalhado de todas as funcionalidades
- **docs/ARCHITECTURE.md**: Documentação técnica da arquitetura
- **SECURITY.md**: Detalhes de segurança e criptografia
- **CONTRIBUTING.md**: Guia para contribuições
- **LICENSE**: Licença MIT
- **CHANGELOG.md**: Este arquivo de mudanças

### 🏗️ Estrutura do Projeto
```
weather-analytics-platform/
├── main.py                 # Código principal (2.234 linhas)
├── requirements.txt        # Dependências Python
├── README.md              # Documentação principal
├── MANUAL_USO.md          # Manual de uso detalhado
├── SECURITY.md            # Documentação de segurança
├── CONTRIBUTING.md        # Guia de contribuições
├── LICENSE                # Licença MIT
├── CHANGELOG.md           # Histórico de mudanças
├── .gitignore            # Arquivos ignorados pelo Git
├── .gitattributes        # Atributos do Git
├── data/                 # Banco de dados SQLite
├── docs/                 # Documentação técnica
└── logs/                 # Logs do sistema
```

### 🎯 Tecnologias Utilizadas
- **Python 3.11+**: Linguagem principal
- **OpenWeatherMap API**: Fonte de dados meteorológicos
- **SQLite**: Banco de dados local
- **Requests**: Comunicação HTTP
- **Schedule**: Agendamento de tarefas
- **Cryptography**: Criptografia de dados sensíveis
- **Threading**: Execução concorrente
- **Logging**: Sistema de logs estruturado

### 📈 Métricas do Projeto
- **Linhas de Código**: 2.234 linhas
- **Classes**: 8 classes principais
- **Métodos**: 50+ métodos
- **Funcionalidades**: 8 funcionalidades principais
- **Cidades Suportadas**: 27 capitais brasileiras
- **Regiões**: 5 regiões do Brasil
- **Dependências**: 3 dependências principais

### 🚀 Capacidades Demonstradas
- **Data Engineering**: Pipeline ETL completo
- **API Integration**: Integração com APIs externas
- **Database Design**: Modelagem e otimização de banco
- **Security**: Implementação de criptografia
- **Error Handling**: Tratamento robusto de erros
- **User Interface**: Interface de linha de comando
- **Documentation**: Documentação técnica completa
- **Code Quality**: Código limpo e bem estruturado

---

## 📝 Notas de Versão

### Versão 1.0.0
Esta é a versão inicial do Weather Analytics Platform, desenvolvida como projeto de portfólio para demonstrar capacidades em Data Engineering, Python e desenvolvimento de sistemas.

### Próximas Versões
- [ ] Interface web com Flask/Django
- [ ] Dashboard interativo com Plotly
- [ ] Suporte a múltiplas APIs meteorológicas
- [ ] Exportação de dados em múltiplos formatos
- [ ] Sistema de alertas por email
- [ ] API REST para integração externa
- [ ] Containerização com Docker
- [ ] Testes automatizados
- [ ] CI/CD pipeline

---

**Desenvolvido por Roberto Carlos da Silva - Data Engineer**
