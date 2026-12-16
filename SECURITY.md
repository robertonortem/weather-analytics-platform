# 🔐 Medidas de Segurança - Weather Analytics Platform

## Visão Geral
Este documento descreve as medidas de segurança implementadas para proteger a API key do OpenWeatherMap contra interceptação, uso indevido e ataques.

## 🛡️ Sistema de Criptografia

### Classe `SecureCrypto`
- **Algoritmo**: Fernet (AES 128 em modo CBC + HMAC-SHA256)
- **Derivação de chave**: PBKDF2-HMAC-SHA256 com 100.000 iterações
- **Salt**: 32 bytes aleatórios gerados por `secrets.token_bytes()`
- **Fingerprint do sistema**: Baseado em hostname, sistema operacional, arquitetura e usuário

### Proteções Implementadas

#### 1. **Criptografia de Dados**
```python
# A API key é criptografada antes do armazenamento
encrypted_key = cipher.encrypt(api_key.encode())
```

#### 2. **Derivação de Chave Baseada no Sistema**
```python
# Chave única baseada no fingerprint do sistema
system_data = f"{platform.node()}{platform.system()}{platform.machine()}{getpass.getuser()}"
fingerprint = hashlib.sha256(system_data.encode()).hexdigest()
```

#### 3. **Verificação de Compatibilidade**
- A API key só pode ser descriptografada no mesmo sistema onde foi criada
- Se detectada incompatibilidade, os arquivos são automaticamente removidos

#### 4. **Metadados de Segurança**
```json
{
  "created_at": "2025-01-XX...",
  "key_length": 32,
  "encrypted": true,
  "system_fingerprint": "a1b2c3d4..."
}
```

## 🔒 Arquivos de Segurança

### Arquivos Criados
- `temp_api_key.enc` - API key criptografada
- `api_key_metadata.json` - Metadados de segurança
- `crypto_salt.bin` - Salt para derivação de chave

### Proteções dos Arquivos
- **Criptografia**: Dados sensíveis sempre criptografados
- **Fingerprint**: Vinculado ao sistema específico
- **Limpeza automática**: Remoção em caso de erro ou incompatibilidade
- **Metadados**: Informações de auditoria e verificação

## 🚨 Medidas Anti-Interceptação

### 1. **Proteção em Memória**
- API key descriptografada apenas quando necessário
- Limpeza automática após uso
- Não armazenamento em variáveis globais

### 2. **Proteção em Disco**
- Arquivos criptografados com chave derivada do sistema
- Salt único por instalação
- Metadados de verificação

### 3. **Proteção de Transmissão**
- Uso de HTTPS para comunicação com API
- Validação de certificados SSL
- Timeout de conexão configurado

## 🔍 Detecção de Ataques

### 1. **Detecção de Sistema Diferente**
```python
if metadata.get("system_fingerprint") != current_fingerprint:
    print("⚠️  API key foi criada em sistema diferente. Removendo por segurança.")
    self.remove_temp_key()
```

### 2. **Detecção de Corrupção**
- Verificação de integridade dos metadados
- Validação da estrutura dos arquivos
- Remoção automática em caso de erro

### 3. **Logs de Segurança**
- Registro de tentativas de acesso
- Logs de erros de criptografia
- Auditoria de operações de chave

## 🛠️ Implementação Técnica

### Dependências de Segurança
```txt
cryptography>=41.0.0  # Biblioteca de criptografia robusta
```

### Bibliotecas Python Utilizadas
- `cryptography.fernet.Fernet` - Criptografia simétrica
- `cryptography.hazmat.primitives.hashes.SHA256` - Hash seguro
- `cryptography.hazmat.primitives.kdf.pbkdf2.PBKDF2HMAC` - Derivação de chave
- `secrets.token_bytes` - Geração de números aleatórios seguros
- `hashlib.sha256` - Funções de hash
- `base64.urlsafe_b64encode` - Codificação segura

## 📋 Boas Práticas Implementadas

### 1. **Princípio do Menor Privilégio**
- API key acessível apenas quando necessário
- Limpeza automática após operações

### 2. **Defesa em Profundidade**
- Múltiplas camadas de proteção
- Verificações redundantes
- Fallbacks seguros

### 3. **Auditoria e Monitoramento**
- Logs detalhados de operações
- Metadados de rastreamento
- Verificação de integridade

## ⚠️ Avisos de Segurança

### Limitações Conhecidas
1. **Proteção do Sistema**: A segurança depende da integridade do sistema operacional
2. **Acesso Físico**: Proteção limitada contra acesso físico direto
3. **Malware**: Vulnerável a keyloggers e malware avançado

### Recomendações
1. **Antivírus**: Manter sistema atualizado
2. **Firewall**: Configurar adequadamente
3. **Backup**: Não fazer backup dos arquivos de criptografia
4. **Ambiente**: Usar em ambiente confiável

## 🔧 Configuração de Segurança

### Parâmetros Configuráveis
- **Iterações PBKDF2**: 100.000 (recomendado)
- **Tamanho do Salt**: 32 bytes
- **Algoritmo de Hash**: SHA-256
- **Timeout de API**: 15 segundos

### Personalização
```python
# Ajustar número de iterações (mais = mais seguro, mais lento)
iterations=100000

# Ajustar timeout de API
API_TIMEOUT = 15
```

## 📊 Níveis de Segurança

### Nível 1: Básico
- Criptografia AES-128
- Salt único
- Verificação de sistema

### Nível 2: Intermediário
- PBKDF2 com 100.000 iterações
- Metadados de auditoria
- Detecção de corrupção

### Nível 3: Avançado
- Fingerprint do sistema
- Limpeza automática
- Logs de segurança

## 🎯 Referências e Modelo de Ameaças

### Referências técnicas
- **Fernet spec** (cryptography.io): AES-128-CBC + HMAC-SHA256 com IV aleatório e timestamp.
- **RFC 8018** (PKCS #5 v2.1): especificação do PBKDF2.
- **OWASP Secrets Management Cheat Sheet**: priorizar variáveis de ambiente / cofres de segredos.

### O que este mecanismo protege (e o que não protege)
| Cenário | Protegido? | Observação |
|---|---|---|
| API key versionada por engano no Git | ✅ | Arquivos `.enc`/`.bin` estão no `.gitignore` e a chave nunca é gravada em texto plano. |
| Cópia dos arquivos para outra máquina | ✅ | A chave derivada depende do *fingerprint* do host; a descriptografia falha fora dele. |
| Adulteração do arquivo criptografado | ✅ | O HMAC do Fernet rejeita qualquer payload modificado. |
| Atacante com acesso ao **mesmo usuário/host** | ❌ | O *fingerprint* (hostname, SO, arquitetura, usuário) é reproduzível localmente: trata-se de **proteção em repouso contra vazamento acidental**, não de um cofre de segredos. |

### Recomendação para produção
Use a variável de ambiente `OPENWEATHER_API_KEY` (já suportada pela CLI) injetada por um cofre de segredos
(GitHub Actions Secrets, Azure Key Vault, AWS Secrets Manager). O cofre local criptografado é indicado apenas
para uso individual em estação de trabalho.

---

**Desenvolvido por**: Roberto Carlos da Silva  
**Versão**: 2.1  
**Licença**: MIT (ver `LICENSE`)
