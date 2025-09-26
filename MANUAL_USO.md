# 📖 Manual de Uso - Weather Analytics Platform

## 🚀 Guia Completo de Utilização

### 📋 Sumário
1. [Primeira Execução](#primeira-execução)
2. [Menu Principal](#menu-principal)
3. [Funcionalidades Detalhadas](#funcionalidades-detalhadas)
4. [Gerenciamento de API Key](#gerenciamento-de-api-key)
5. [Sistema de Logs](#sistema-de-logs)
6. [Agendamento Automático](#agendamento-automático)
7. [Solução de Problemas](#solução-de-problemas)

---

## 🎯 Primeira Execução

### 1. Preparação do Ambiente
```bash
# Instalar dependências
pip install -r requirements.txt

# Executar o sistema
python main.py
```

### 2. Configuração da API Key
Na primeira execução, o sistema solicitará sua API key:

```
🔑 CONFIGURAÇÃO DA API KEY
═══════════════════════════
Você precisa de uma API key do OpenWeatherMap para continuar.

📝 Como obter:
1. Acesse: https://openweathermap.org/api
2. Crie uma conta gratuita
3. Acesse 'API Keys' no painel
4. Copie sua API key

Digite sua API key: [sua-api-key-aqui]
```

**Dica**: A API key será criptografada e armazenada temporariamente para próximas sessões.

---

## 🖥️ Menu Principal

Após configurar a API key, você verá o menu principal:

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

---

## 📊 Funcionalidades Detalhadas

### 1️⃣ **Coletar Dados de Todas as Capitais**

Esta opção inicia uma coleta completa de dados meteorológicos:

```
🌤️ COLETANDO DADOS METEOROLÓGICOS
═══════════════════════════════════════

Coletando dados: |████████████████████████████████| 100.0% (27/27) 
✅ Coleta concluída: 27/27 cidades em 32.1s

📊 RESUMO DA COLETA:
• Total de cidades: 27
• Sucessos: 27
• Falhas: 0
• Tempo total: 32.1s
• Taxa de sucesso: 100%
```

**O que acontece:**
- Coleta dados de todas as 27 capitais brasileiras
- Respeita rate limiting (0.3s entre chamadas)
- Salva dados no banco SQLite
- Mostra progresso em tempo real

### 2️⃣ **Relatório em Tempo Real**

Exibe um dashboard com dados atuais:

```
📊 RELATÓRIO METEOROLÓGICO EM TEMPO REAL
═══════════════════════════════════════════════════════════════════

🕐 Última atualização: 24/01/2025 14:30:15
📈 Total de registros: 81

🌡️ TEMPERATURAS POR REGIÃO:
┌─────────────────┬─────────┬─────────┬─────────┐
│ Região          │ Mín(°C) │ Máx(°C) │ Méd(°C) │
├─────────────────┼─────────┼─────────┼─────────┤
│ Norte           │  24.5   │  32.1   │  28.3   │
│ Nordeste        │  26.8   │  34.2   │  30.5   │
│ Centro-Oeste    │  22.1   │  29.7   │  25.9   │
│ Sudeste         │  18.3   │  28.5   │  23.4   │
│ Sul             │  15.2   │  25.8   │  20.5   │
└─────────────────┴─────────┴─────────┴─────────┘

🌟 DESTAQUES:
• 🔥 Mais quente: Fortaleza (34.2°C)
• 🧊 Mais frio: Porto Alegre (15.2°C)
• 💧 Maior umidade: Manaus (89%)
• 🌬️ Maior vento: Natal (8.5 m/s)
```

### 3️⃣ **Relatório Histórico**

Analisa tendências baseadas nos dados armazenados:

```
📈 RELATÓRIO HISTÓRICO
═══════════════════════════════════════

📊 Período analisado: Últimos 30 dias
📈 Total de registros: 2.430

🌡️ ANÁLISE DE TEMPERATURA:
• Temperatura média nacional: 25.8°C
• Maior variação térmica: Brasília (19.2°C)
• Menor variação térmica: Manaus (3.1°C)

📊 PADRÕES REGIONAIS:
• Norte: Temperatura estável, alta umidade
• Nordeste: Temperaturas altas, baixa variação
• Centro-Oeste: Maior amplitude térmica
• Sudeste: Variação moderada
• Sul: Temperaturas mais baixas, alta variação
```

### 4️⃣ **Análise Estatística Avançada**

Fornece análise estatística detalhada:

```
🔬 ANÁLISE ESTATÍSTICA AVANÇADA
═══════════════════════════════════════

📊 ESTATÍSTICAS DESCRITIVAS:

🌡️ TEMPERATURA (°C):
• Média: 25.8
• Mediana: 26.1  
• Desvio Padrão: 4.2
• Mínimo: 12.5 (Porto Alegre)
• Máximo: 37.8 (Teresina)

💧 UMIDADE (%):
• Média: 68.5
• Mediana: 70.0
• Desvio Padrão: 12.8
• Mínimo: 35 (Brasília)
• Máximo: 95 (Manaus)

🌬️ VELOCIDADE DO VENTO (m/s):
• Média: 3.2
• Mediana: 2.8
• Desvio Padrão: 1.9
• Mínimo: 0.5 (Cuiabá)
• Máximo: 9.2 (Natal)
```

### 5️⃣ **Configurar Agendamento**

Permite configurar coletas automáticas:

```
⏰ CONFIGURAÇÃO DE AGENDAMENTO
═══════════════════════════════════════

📋 OPÇÕES DE AGENDAMENTO:
1️⃣  A cada X minutos
2️⃣  A cada X horas  
3️⃣  Diariamente em horário específico
4️⃣  Parar agendamento atual
0️⃣  Voltar ao menu principal

Escolha uma opção (0-4): 2

⏰ Digite o intervalo em horas (1-23): 6

✅ Agendamento configurado!
📊 Próxima execução: 24/01/2025 20:30:15
⚠️  Consumo estimado: 108 chamadas/dia (10.8% do limite)
```

---

## 🔐 Gerenciamento de API Key

### 7️⃣ **Gerenciar API Key Temporária**

```
🔑 GERENCIAMENTO DE API KEY TEMPORÁRIA
═══════════════════════════════════════

📄 STATUS: API key temporária encontrada
🔑 Chave: a1b2c3d4...xyz9
🔐 Criptografado: ✅ Sim
🖥️ Sistema compatível: ✅ Sim
📅 Criado em: 2025-01-24T14:25:30

📋 OPÇÕES:
1️⃣  Salvar API key atual temporariamente
2️⃣  Carregar API key temporária
3️⃣  Remover API key temporária
4️⃣  Verificar status do arquivo
0️⃣  Voltar ao menu principal
```

**Recursos de Segurança:**
- API key criptografada com AES-128
- Só funciona no mesmo computador
- Verificação de integridade automática
- Limpeza automática em caso de erro

---

## 📝 Sistema de Logs

### 6️⃣ **Consultar Logs do Sistema**

```
📋 CONSULTA DE LOGS DO SISTEMA
═══════════════════════════════════════

📋 OPÇÕES DE CONSULTA:
1️⃣  Últimas 50 linhas
2️⃣  Últimas 100 linhas
3️⃣  Últimas 500 linhas
4️⃣  Logs de hoje
5️⃣  Logs dos últimos 7 dias
6️⃣  Filtrar por tipo (INFO, ERROR, WARNING)
0️⃣  Voltar ao menu principal

Escolha uma opção (0-6): 1

📊 ÚLTIMAS 50 LINHAS DO LOG:
═══════════════════════════════════════
2025-01-24 14:30:15 [INFO] Coleta iniciada para 27 cidades
2025-01-24 14:30:16 [INFO] São Paulo: dados coletados com sucesso
2025-01-24 14:30:17 [INFO] Rio de Janeiro: dados coletados com sucesso
...
2025-01-24 14:31:47 [INFO] Coleta concluída: 27/27 cidades
```

---

## ⏰ Agendamento Automático

### Como Funciona
1. **Configuração**: Escolha intervalo (minutos, horas ou diário)
2. **Execução**: Sistema coleta dados automaticamente
3. **Monitoramento**: Logs registram cada execução
4. **Controle**: Respeita limites da API automaticamente

### Exemplos de Uso

**Coleta a cada 6 horas:**
```bash
# Execuções diárias: 4x
# Chamadas por dia: 4 × 27 = 108
# Percentual do limite: 10.8%
```

**Coleta diária às 08:00:**
```bash
# Execuções diárias: 1x
# Chamadas por dia: 1 × 27 = 27
# Percentual do limite: 2.7%
```

---

## 🔧 Solução de Problemas

### Problemas Comuns

#### 1. **Erro de API Key**
```
❌ Erro: API key inválida ou expirada
```
**Solução:**
- Verificar se a API key está correta
- Confirmar que a conta OpenWeatherMap está ativa
- Usar opção 7 do menu para reconfigurar

#### 2. **Limite de API Excedido**
```
❌ Erro: Limite diário de chamadas excedido
```
**Solução:**
- Aguardar reset diário (meia-noite UTC)
- Reduzir frequência de coletas agendadas
- Considerar upgrade da conta OpenWeatherMap

#### 3. **Erro de Conexão**
```
❌ Erro: Falha na conexão com a API
```
**Solução:**
- Verificar conexão com internet
- Tentar novamente em alguns minutos
- Verificar se OpenWeatherMap está online

#### 4. **Arquivo de API Key Corrompido**
```
⚠️ API key foi criada em sistema diferente. Removendo por segurança.
```
**Solução:**
- Normal quando usar em computador diferente
- Reconfigurar API key no novo sistema
- Usar opção 7 para gerenciar chaves

### Dicas de Uso

#### 📈 **Maximizar Eficiência**
- Use agendamento para coletas regulares
- Monitore uso da API no menu principal
- Configure intervalos baseados na necessidade

#### 🔒 **Segurança**
- API key é criptografada automaticamente
- Arquivo temporário é específico do sistema
- Limpeza automática ao sair do programa

#### 📊 **Análise de Dados**
- Colete dados regularmente para análises históricas
- Use relatórios em tempo real para situação atual
- Análise estatística requer pelo menos 27 registros

---

## 📞 Suporte

### Recursos de Ajuda
- **Menu 8**: Informações sobre o sistema
- **Logs**: Diagnóstico de problemas
- **Documentação**: README.md e SECURITY.md

### Informações Técnicas
- **Python**: 3.11+
- **Dependências**: Listadas em requirements.txt
- **Banco**: SQLite (criado automaticamente)
- **Logs**: Salvos em logs/weather_analytics.log

---

**Desenvolvido por Roberto Carlos da Silva - Data Engineer**  
**Versão**: 1.0 | **Data**: Janeiro 2025
