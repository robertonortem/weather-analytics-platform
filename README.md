# 🌤️ Weather Analytics Platform

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![OpenWeatherMap](https://img.shields.io/badge/API-OpenWeatherMap-orange.svg)](https://openweathermap.org)

> **Sistema de análise meteorológica para todas as capitais brasileiras**

## 📋 Visão Geral

O **Weather Analytics Platform** é um sistema completo de coleta, processamento e análise de dados meteorológicos em tempo real de todas as 27 capitais brasileiras. Desenvolvido com foco em performance, confiabilidade e segurança.

## 🚀 Características Principais

### 📊 **Cobertura Nacional Completa**
- ✅ **27 capitais brasileiras** (26 estados + DF)
- ✅ **5 regiões geográficas** cobertas
- ✅ **Dados em tempo real** via OpenWeatherMap API
- ✅ **Análise regional** e comparativa

### 🔧 **Funcionalidades Avançadas**
- 🔄 **Coleta automática** com agendamento inteligente
- 📈 **Análise estatística** avançada
- 📊 **Visualização de dados** em ASCII
- 🗄️ **Armazenamento SQLite** otimizado
- 📝 **Sistema de logging** profissional
- ⚡ **Rate limiting** e controle de API
- 🔐 **Criptografia** para proteção de API keys

### 🎯 **Interface Intuitiva**
- 🖥️ **Menu interativo** sem necessidade de reinicialização
- 📊 **Dashboard em tempo real**
- 📈 **Relatórios históricos**
- ⏰ **Agendamento flexível** (minutos, horas, dias)
- 🔍 **Monitoramento de status** da API

## 🏗️ Arquitetura do Sistema

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Data Source   │───▶│   ETL Pipeline  │───▶│   Analytics    │
│ OpenWeatherMap  │    │                 │    │   & Reports    │
│      API        │    │ • Extract       │    │                 │
└─────────────────┘    │ • Transform     │    │ • Statistics    │
                       │ • Load          │    │ • Visualization│
                       └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   Data Storage  │
                       │   SQLite DB     │
                       └─────────────────┘
```

## 📦 Instalação

### Pré-requisitos
- Python 3.11+
- Conta OpenWeatherMap (API Key gratuita)

### Instalação Rápida

```bash
# Clone o repositório
git clone https://github.com/robertocarlos/weather-analytics-platform.git
cd weather-analytics-platform

# Instale as dependências
pip install -r requirements.txt

# Execute o sistema
python main.py
```

## 🔑 Configuração

### 1. Obter API Key
1. Acesse [OpenWeatherMap](https://openweathermap.org/api)
2. Crie uma conta gratuita
3. Obtenha sua API Key

### 2. Configurar Sistema
```python
# O sistema solicitará sua API Key na primeira execução
# A chave será armazenada temporariamente com criptografia
```

## 🎮 Como Usar

### Menu Principal
```
🌤️ WEATHER ANALYTICS PLATFORM
═══════════════════════════════════════

🔑 API Key: ✅ Configurada
📊 Scheduler: ⏸️ Inativo
📈 Chamadas restantes hoje: 950/1000

📋 OPÇÕES DISPONÍVEIS:
1️⃣  Coletar dados de todas as capitais
2️⃣  Relatório em tempo real
3️⃣  Relatório histórico
4️⃣  Análise estatística avançada
5️⃣  Configurar agendamento
6️⃣  Consultar logs do sistema
7️⃣  Gerenciar API Key Temporária
8️⃣  Sobre o Sistema
0️⃣  Sair

Escolha uma opção (0-8):
```

### Funcionalidades Disponíveis

#### 1️⃣ **Coleta de Dados**
- Coleta dados de todas as 27 capitais brasileiras
- Processamento individual confiável
- Rate limiting automático
- Barra de progresso visual

#### 2️⃣ **Relatório em Tempo Real**
- Dashboard atualizado
- Estatísticas regionais
- Comparação entre capitais

#### 3️⃣ **Relatório Histórico**
- Análise de tendências
- Dados históricos do banco
- Padrões climáticos

#### 4️⃣ **Análise Estatística**
- Estatísticas descritivas
- Correlações climáticas
- Detecção de valores extremos

#### 5️⃣ **Agendamento**
- Coleta automática configurável
- Intervalos flexíveis
- Monitoramento de limites da API

#### 6️⃣ **Consultar Logs**
- Visualização de logs do sistema
- Filtros por data, tipo e quantidade
- Consulta estática (não em tempo real)

#### 7️⃣ **Gerenciar API Key**
- Salvar API key temporariamente
- Carregar API key existente
- Remover API key salva
- Verificar status de criptografia

## 📊 Dados Coletados

### Informações Meteorológicas
- 🌡️ **Temperatura** (atual, mínima, máxima, sensação)
- 💧 **Umidade** relativa
- 🌬️ **Vento** (velocidade, direção, rajadas)
- ☁️ **Nuvens** e visibilidade
- 🌧️ **Precipitação** (chuva, neve)
- 🌅 **Nascer/pôr do sol**
- 📍 **Coordenadas** geográficas

### Metadados
- 🏙️ **Cidade** e estado
- 🌍 **Região** geográfica
- ⏰ **Timestamp** de coleta
- 🔗 **Fonte** dos dados
- 🆔 **ID** da cidade

## 🗄️ Estrutura do Banco de Dados

```sql
CREATE TABLE weather_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city_name TEXT NOT NULL,
    country TEXT NOT NULL,
    region TEXT NOT NULL,
    state TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    temperature REAL,
    feels_like REAL,
    temp_min REAL,
    temp_max REAL,
    pressure REAL,
    humidity INTEGER,
    weather_main TEXT,
    weather_description TEXT,
    wind_speed REAL,
    wind_direction INTEGER,
    cloudiness INTEGER,
    visibility INTEGER,
    sunrise INTEGER,
    sunset INTEGER,
    data_source TEXT,
    collected_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

## 🔐 Segurança

### Proteção de API Keys
- **Criptografia AES-128** com HMAC-SHA256
- **Derivação de chave** baseada no sistema
- **Fingerprint único** por computador
- **Armazenamento temporário** seguro

### Medidas de Segurança
- ✅ **Criptografia** de dados sensíveis
- ✅ **Verificação de sistema** para API keys
- ✅ **Limpeza automática** de arquivos
- ✅ **Logs de segurança** e auditoria

## 📈 Performance e Limites

### API OpenWeatherMap
- 📊 **Limite diário:** 1000 chamadas (conta gratuita)
- ⏱️ **Rate limiting:** 0.3 segundos entre chamadas
- 🔄 **Coleta completa:** ~30-35 segundos
- 📈 **Eficiência:** 27 chamadas por execução

### Otimizações Implementadas
- ⚡ **Rate limiting** inteligente
- 🔄 **Retry logic** com backoff exponencial
- 📊 **Monitoramento** de uso da API
- 💾 **Armazenamento** otimizado
- 🎯 **Barras de progresso** para feedback visual

## 🛠️ Tecnologias Utilizadas

- **Python 3.11+** - Linguagem principal
- **SQLite** - Banco de dados
- **Requests** - Cliente HTTP
- **Schedule** - Agendamento de tarefas
- **Cryptography** - Criptografia de dados
- **OpenWeatherMap API** - Fonte de dados

## 📁 Estrutura do Projeto

```
weather-analytics-platform/
├── 📄 main.py                    # Sistema principal
├── 📄 requirements.txt           # Dependências
├── 📄 README.md                  # Documentação
├── 📄 SECURITY.md                # Documentação de segurança
├── 📁 data/                      # Banco de dados
│   └── 📄 weather_data.db       # Dados meteorológicos
├── 📁 logs/                      # Logs do sistema
│   └── 📄 weather_analytics.log # Log de operações
└── 📁 docs/                      # Documentação técnica
    └── 📄 ARCHITECTURE.md        # Arquitetura do sistema
```

## 🤝 Contribuição

Contribuições são bem-vindas! Para contribuir:

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

## 📄 Licença

Este projeto está licenciado sob a Licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

## 👨‍💻 Autor

**Roberto Carlos da Silva**
- Data Engineer
- Especialista em ETL e Analytics
- Desenvolvedor Python

## 📞 Contato

- 📧 Email: robertonortem@gmail.com
- 💼 LinkedIn: [Roberto Carlos da Silva](https://www.linkedin.com/in/roberto-carlos-da-silva-500b5027/)
- 🐙 GitHub: [robertocarlos](https://github.com/robertonortem)

---

⭐ **Se este projeto foi útil, considere dar uma estrela!** ⭐