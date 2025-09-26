#!/usr/bin/env python3
"""
Weather Analytics Platform - Sistema Principal
Sistema de análise meteorológica para capitais brasileiras

Este sistema coleta dados meteorológicos de todas as 27 capitais brasileiras
usando a API do OpenWeatherMap, processa e analisa os dados, e apresenta
relatórios estatísticos e visualizações.

Funcionalidades:
- Coleta automática de dados meteorológicos
- Análise estatística regional
- Visualização de dados em tempo real
- Agendamento de coletas
- Armazenamento seguro de API keys

Autor: Roberto Carlos da Silva
Data: 2025-01-24
"""

# Imports da biblioteca padrão do Python
import os
import sys
import sqlite3
import time
import threading
import logging
import signal
import base64
import hashlib
import secrets
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional

# Imports de dependências externas
import requests
import schedule
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# =============================================================================
# SISTEMA DE CRIPTOGRAFIA PARA API KEYS
# =============================================================================

class SecureCrypto:
    """
    Sistema de criptografia para proteger API keys contra interceptação.
    
    Usa Fernet (AES-128 + HMAC-SHA256) com chave derivada do fingerprint
    do sistema, garantindo que a API key só funcione no mesmo computador
    onde foi criada.
    """
    
    def __init__(self):
        self.salt_file = Path("crypto_salt.bin")
        self.key_file = Path("crypto_key.bin")
        self.salt = None
        self.key = None
        self.cipher = None
        self._initialize_crypto()
    
    def _initialize_crypto(self):
        """
        Inicializa o sistema de criptografia.
        
        Gera um salt único se não existir, ou carrega o existente.
        Deriva uma chave de criptografia baseada no fingerprint do sistema
        usando PBKDF2 com 100.000 iterações para segurança.
        """
        try:
            # Gerar ou carregar salt único
            if self.salt_file.exists():
                with open(self.salt_file, 'rb') as f:
                    self.salt = f.read()
            else:
                # Gerar salt aleatório de 32 bytes
                self.salt = secrets.token_bytes(32)
                with open(self.salt_file, 'wb') as f:
                    f.write(self.salt)
            
            # Derivar chave de criptografia baseada no sistema
            system_info = self._get_system_fingerprint()
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=self.salt,
                iterations=100000,  # 100k iterações para segurança
            )
            self.key = base64.urlsafe_b64encode(kdf.derive(system_info.encode()))
            self.cipher = Fernet(self.key)
            
        except Exception as e:
            print(f"❌ Erro ao inicializar criptografia: {e}")
            self.cipher = None
    
    def _get_system_fingerprint(self) -> str:
        """
        Gera uma impressão digital única do sistema.
        
        Combina informações do sistema (hostname, SO, arquitetura, usuário)
        para criar um fingerprint único que garante que a API key só funcione
        no mesmo computador onde foi criada.
        """
        try:
            import platform
            import getpass
            
            # Combinar informações únicas do sistema
            system_data = f"{platform.node()}{platform.system()}{platform.machine()}{getpass.getuser()}"
            return hashlib.sha256(system_data.encode()).hexdigest()
        except:
            # Fallback se não conseguir obter informações do sistema
            return "default_fingerprint_weather_analytics_platform"
    
    def encrypt_data(self, data: str) -> str:
        """Criptografa dados sensíveis."""
        if not self.cipher:
            raise Exception("Sistema de criptografia não inicializado")
        
        try:
            encrypted_data = self.cipher.encrypt(data.encode())
            return base64.urlsafe_b64encode(encrypted_data).decode()
        except Exception as e:
            raise Exception(f"Erro ao criptografar dados: {e}")
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """Descriptografa dados sensíveis."""
        if not self.cipher:
            raise Exception("Sistema de criptografia não inicializado")
        
        try:
            decoded_data = base64.urlsafe_b64decode(encrypted_data.encode())
            decrypted_data = self.cipher.decrypt(decoded_data)
            return decrypted_data.decode()
        except Exception as e:
            raise Exception(f"Erro ao descriptografar dados: {e}")
    
    def cleanup(self):
        """Remove arquivos de criptografia."""
        try:
            if self.salt_file.exists():
                self.salt_file.unlink()
            if self.key_file.exists():
                self.key_file.unlink()
        except Exception as e:
            print(f"⚠️  Erro ao limpar arquivos de criptografia: {e}")

# =============================================================================
# GERENCIADOR DE API KEYS COM CRIPTOGRAFIA
# =============================================================================

class APIKeyManager:
    """
    Gerencia API keys com armazenamento temporário criptografado.
    
    Salva a API key em arquivo criptografado que só pode ser descriptografado
    no mesmo sistema onde foi criada, protegendo contra interceptação e uso
    indevido em outros computadores.
    """
    
    def __init__(self):
        self.temp_file = Path("temp_api_key.enc")
        self.crypto = SecureCrypto()
        self.metadata_file = Path("api_key_metadata.json")
    
    def save_temp_key(self, api_key: str) -> bool:
        """Salva API key temporariamente em arquivo criptografado."""
        try:
            # Criptografar API key
            encrypted_key = self.crypto.encrypt_data(api_key)
            
            # Salvar chave criptografada
            with open(self.temp_file, 'w', encoding='utf-8') as f:
                f.write(encrypted_key)
            
            # Salvar metadados
            metadata = {
                "created_at": datetime.now().isoformat(),
                "key_length": len(api_key),
                "encrypted": True,
                "system_fingerprint": self.crypto._get_system_fingerprint()[:16] + "..."
            }
            
            import json
            with open(self.metadata_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2)
            
            return True
        except Exception as e:
            print(f"❌ Erro ao salvar API key criptografada: {e}")
            return False
    
    def load_temp_key(self) -> str:
        """Carrega API key temporária do arquivo criptografado."""
        try:
            if not self.temp_file.exists():
                return None
            
            # Verificar metadados
            if self.metadata_file.exists():
                import json
                with open(self.metadata_file, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                
                # Verificar se foi criado no mesmo sistema
                current_fingerprint = self.crypto._get_system_fingerprint()[:16] + "..."
                if metadata.get("system_fingerprint") != current_fingerprint:
                    print("⚠️  API key foi criada em sistema diferente. Removendo por segurança.")
                    self.remove_temp_key()
                    return None
            
            # Carregar e descriptografar
            with open(self.temp_file, 'r', encoding='utf-8') as f:
                encrypted_key = f.read().strip()
            
            decrypted_key = self.crypto.decrypt_data(encrypted_key)
            return decrypted_key
            
        except Exception as e:
            print(f"❌ Erro ao carregar API key criptografada: {e}")
            # Se houver erro, remover arquivos corrompidos
            self.remove_temp_key()
            return None
    
    def remove_temp_key(self) -> bool:
        """Remove arquivos de API key temporária."""
        try:
            removed = False
            if self.temp_file.exists():
                self.temp_file.unlink()
                removed = True
            if self.metadata_file.exists():
                self.metadata_file.unlink()
                removed = True
            return removed
        except Exception as e:
            print(f"❌ Erro ao remover API key: {e}")
            return False
    
    def has_temp_key(self) -> bool:
        """Verifica se existe API key temporária."""
        return self.temp_file.exists() and self.metadata_file.exists()
    
    def get_key_info(self) -> dict:
        """Retorna informações sobre a chave armazenada."""
        if not self.has_temp_key():
            return {"exists": False}
        
        try:
            import json
            with open(self.metadata_file, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            
            # Verificar compatibilidade do sistema
            current_fingerprint = self.crypto._get_system_fingerprint()[:16] + "..."
            compatible = metadata.get("system_fingerprint") == current_fingerprint
            
            return {
                "exists": True,
                "created_at": metadata.get("created_at"),
                "key_length": metadata.get("key_length"),
                "encrypted": metadata.get("encrypted", False),
                "system_compatible": compatible,
                "fingerprint": current_fingerprint
            }
        except Exception as e:
            return {"exists": False, "error": str(e)}

# =============================================================================
# INDICADORES DE PROGRESSO
# =============================================================================

class ProgressIndicator:
    """
    Exibe barras de progresso para operações longas.
    
    Mostra progresso visual com barra ASCII, porcentagem e tempo decorrido
    para operações como coleta de dados de múltiplas cidades.
    """
    
    def __init__(self, total: int, description: str = "Processando"):
        self.total = total
        self.current = 0
        self.description = description
        self.start_time = time.time()
    
    def update(self, increment: int = 1, message: str = ""):
        """Atualiza o progresso."""
        self.current += increment
        percentage = (self.current / self.total) * 100
        elapsed = time.time() - self.start_time
        
        # Barra de progresso simples
        bar_length = 30
        filled_length = int(bar_length * self.current // self.total)
        bar = '█' * filled_length + '-' * (bar_length - filled_length)
        
        print(f"\r{self.description}: |{bar}| {percentage:.1f}% ({self.current}/{self.total}) {message}", end='', flush=True)
        
        if self.current >= self.total:
            print()  # Nova linha ao completar
    
    def complete(self, message: str = "Concluído"):
        """Marca como completo."""
        elapsed = time.time() - self.start_time
        print(f"\n✅ {message} em {elapsed:.1f}s")

# =============================================================================
# CONFIGURAÇÕES DO SISTEMA
# =============================================================================

class Config:
    """
    Configurações centralizadas do sistema.
    
    Define todas as constantes, URLs, limites e configurações usadas
    em todo o sistema, facilitando manutenção e ajustes.
    """
    
    # Configurações da API OpenWeatherMap
    API_BASE_URL = "https://api.openweathermap.org/data/2.5"
    API_TIMEOUT = 15  # timeout em segundos
    API_RATE_LIMIT = 0.3  # pausa entre chamadas para respeitar limites
    
    # Controle de limites da API
    DAILY_LIMIT_FREE = 1000  # limite diário da conta gratuita
    DAILY_LIMIT_CALLS_PER_CITY = 27  # 27 cidades por execução completa
    SAFETY_MARGIN = 0.8  # usar apenas 80% do limite para segurança
    
    # Configurações do banco de dados
    DATABASE_PATH = Path(__file__).parent / "data" / "weather_data.db"
    
    # Configurações de logging
    LOG_DIR = Path(__file__).parent / "logs"
    LOG_FILE = LOG_DIR / "weather_analytics.log"
    
    # Configuração das cidades - todas as 27 capitais brasileiras
    CITIES_WITH_IDS = {
        # Sudeste
        "São Paulo": {"id": 3448439, "name": "São Paulo", "country": "BR", "state": "SP", "region": "Sudeste"},
        "Rio de Janeiro": {"id": 3451190, "name": "Rio de Janeiro", "country": "BR", "state": "RJ", "region": "Sudeste"},
        "Belo Horizonte": {"id": 3470127, "name": "Belo Horizonte", "country": "BR", "state": "MG", "region": "Sudeste"},
        "Vitória": {"id": 3445026, "name": "Vitória", "country": "BR", "state": "ES", "region": "Sudeste"},
        # Sul
        "Porto Alegre": {"id": 3452925, "name": "Porto Alegre", "country": "BR", "state": "RS", "region": "Sul"},
        "Curitiba": {"id": 3464975, "name": "Curitiba", "country": "BR", "state": "PR", "region": "Sul"},
        "Florianópolis": {"id": 3463237, "name": "Florianópolis", "country": "BR", "state": "SC", "region": "Sul"},
        # Nordeste
        "Salvador": {"id": 3448433, "name": "Salvador", "country": "BR", "state": "BA", "region": "Nordeste"},
        "Recife": {"id": 3390760, "name": "Recife", "country": "BR", "state": "PE", "region": "Nordeste"},
        "Fortaleza": {"id": 3399415, "name": "Fortaleza", "country": "BR", "state": "CE", "region": "Nordeste"},
        "Natal": {"id": 3394023, "name": "Natal", "country": "BR", "state": "RN", "region": "Nordeste"},
        "João Pessoa": {"id": 3397277, "name": "João Pessoa", "country": "BR", "state": "PB", "region": "Nordeste"},
        "Maceió": {"id": 3395981, "name": "Maceió", "country": "BR", "state": "AL", "region": "Nordeste"},
        "Aracaju": {"id": 3471872, "name": "Aracaju", "country": "BR", "state": "SE", "region": "Nordeste"},
        "São Luís": {"id": 3386496, "name": "São Luís", "country": "BR", "state": "MA", "region": "Nordeste"},
        "Teresina": {"id": 3388368, "name": "Teresina", "country": "BR", "state": "PI", "region": "Nordeste"},
        # Norte
        "Manaus": {"id": 3394023, "name": "Manaus", "country": "BR", "state": "AM", "region": "Norte"},
        "Belém": {"id": 3405870, "name": "Belém", "country": "BR", "state": "PA", "region": "Norte"},
        "Porto Velho": {"id": 3662762, "name": "Porto Velho", "country": "BR", "state": "RO", "region": "Norte"},
        "Rio Branco": {"id": 3662574, "name": "Rio Branco", "country": "BR", "state": "AC", "region": "Norte"},
        "Macapá": {"id": 3396016, "name": "Macapá", "country": "BR", "state": "AP", "region": "Norte"},
        "Boa Vista": {"id": 3664980, "name": "Boa Vista", "country": "BR", "state": "RR", "region": "Norte"},
        "Palmas": {"id": 3453643, "name": "Palmas", "country": "BR", "state": "TO", "region": "Norte"},
        # Centro-Oeste
        "Brasília": {"id": 3469058, "name": "Brasília", "country": "BR", "state": "DF", "region": "Centro-Oeste"},
        "Goiânia": {"id": 3462377, "name": "Goiânia", "country": "BR", "state": "GO", "region": "Centro-Oeste"},
        "Campo Grande": {"id": 3467747, "name": "Campo Grande", "country": "BR", "state": "MS", "region": "Centro-Oeste"},
        "Cuiabá": {"id": 3465038, "name": "Cuiabá", "country": "BR", "state": "MT", "region": "Centro-Oeste"}
    }
    


# =============================================================================
# SISTEMA DE LOGGING
# =============================================================================

class LoggerManager:
    """
    Gerencia logs do sistema com controle de exibição.
    
    Configura logging para arquivo e console, com opções para controlar
    quando os logs são exibidos na tela ou apenas salvos em arquivo.
    """
    
    def __init__(self, config: Config):
        self.config = config
        self.logger = None
        self._setup_logging()
    
    def _setup_logging(self):
        """Configura sistema de logging."""
        # Criar diretório de logs se não existir
        self.config.LOG_DIR.mkdir(exist_ok=True)
        
        # Configurar logger
        self.logger = logging.getLogger('weather_analytics')
        self.logger.setLevel(logging.INFO)
        
        # Evitar duplicação de handlers
        if self.logger.handlers:
            return
        
        # Handler para arquivo (sempre ativo)
        file_handler = logging.FileHandler(self.config.LOG_FILE, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        
        # Formato das mensagens
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
        
        # NÃO adicionar handler de console - logs de console serão controlados manualmente
    
    def info(self, message: str):
        """Log de informação."""
        self.logger.info(message)
    
    def warning(self, message: str):
        """Log de aviso."""
        self.logger.warning(message)
    
    def error(self, message: str):
        """Log de erro."""
        self.logger.error(message)
    
    def scheduler_info(self, message: str):
        """Log específico do scheduler."""
        self.logger.info(f"[SCHEDULER] {message}")
    
    def collection_info(self, message: str):
        """Log específico de coleta."""
        self.logger.info(f"[COLLECTION] {message}")
    
    def action_log(self, message: str):
        """Log específico de ações do sistema."""
        self.logger.info(f"[ACTION] {message}")
    
    def get_logs(self, lines: int = 50, date_filter: str = None) -> List[str]:
        """Consulta estática de logs com filtros."""
        try:
            if not self.config.LOG_FILE.exists():
                return ["📭 Nenhum log encontrado."]
            
            with open(self.config.LOG_FILE, 'r', encoding='utf-8') as f:
                all_lines = f.readlines()
            
            # Filtrar por data se especificado
            if date_filter:
                filtered_lines = []
                for line in all_lines:
                    if date_filter in line:
                        filtered_lines.append(line)
                all_lines = filtered_lines
            
            # Retornar últimas N linhas
            return [line.strip() for line in all_lines[-lines:]]
            
        except Exception as e:
            return [f"❌ Erro ao ler logs: {e}"]
    
    def get_log_stats(self) -> Dict[str, Any]:
        """Estatísticas dos logs."""
        try:
            if not self.config.LOG_FILE.exists():
                return {"total_lines": 0, "file_size": 0, "last_modified": None}
            
            with open(self.config.LOG_FILE, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            file_stats = self.config.LOG_FILE.stat()
            
            return {
                "total_lines": len(lines),
                "file_size": file_stats.st_size,
                "last_modified": datetime.fromtimestamp(file_stats.st_mtime).strftime('%d/%m/%Y %H:%M:%S')
            }
            
        except Exception as e:
            return {"error": str(e)}


# =============================================================================
# GERENCIAMENTO DE BANCO DE DADOS
# =============================================================================

class DatabaseManager:
    """
    Gerencia operações com o banco de dados SQLite.
    
    Fornece métodos para criar tabelas, inserir dados meteorológicos,
    executar consultas e gerenciar conexões de forma segura.
    """
    
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(exist_ok=True)
    
    def __enter__(self):
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        return self.conn.cursor()
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            self.conn.commit()
        self.conn.close()


# =============================================================================
# PIPELINE ETL PARA DADOS METEOROLÓGICOS
# =============================================================================

class WeatherETL:
    """
    Pipeline ETL (Extract, Transform, Load) para dados meteorológicos.
    
    Coleta dados da API OpenWeatherMap, transforma e enriquece os dados
    com informações regionais, e carrega no banco de dados SQLite.
    """
    
    def __init__(self, api_key: str, logger_manager=None):
        self.api_key = api_key
        self.config = Config()
        self.logger_manager = logger_manager
        self.stats = {
            'api_calls': 0,
            'successful_calls': 0,
            'failed_calls': 0,
            'records_inserted': 0
        }
    
    
    def setup_database(self) -> bool:
        """Configura o banco de dados."""
        try:
            with DatabaseManager(self.config.DATABASE_PATH) as cursor:
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS weather_data (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        city_name TEXT NOT NULL,
                        country TEXT NOT NULL,
                        region TEXT,
                        state TEXT,
                        latitude REAL,
                        longitude REAL,
                        temperature REAL NOT NULL,
                        feels_like REAL NOT NULL,
                        temp_min REAL,
                        temp_max REAL,
                        pressure REAL NOT NULL,
                        humidity INTEGER NOT NULL,
                        wind_speed REAL,
                        wind_direction INTEGER,
                        weather_main TEXT NOT NULL,
                        weather_description TEXT NOT NULL,
                        cloudiness INTEGER,
                        visibility INTEGER,
                        api_timestamp TIMESTAMP NOT NULL,
                        collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(city_name, api_timestamp)
                    )
                """)
                
                # Índices para performance
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_city_time ON weather_data(city_name, collected_at)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_temperature ON weather_data(temperature)")
            
            return True
        except Exception as e:
            print(f"❌ Erro ao configurar banco: {e}")
            return False
    
    def fetch_weather_data(self, city: str) -> Optional[Dict[str, Any]]:
        """Busca dados meteorológicos para uma cidade."""
        try:
            self.stats['api_calls'] += 1
            
            url = f"{self.config.API_BASE_URL}/weather"
            params = {
                'q': city,
                'appid': self.api_key,
                'units': 'metric',
                'lang': 'pt_br'
            }
            
            response = requests.get(url, params=params, timeout=self.config.API_TIMEOUT)
            response.raise_for_status()
            
            data = response.json()
            self.stats['successful_calls'] += 1
            
            # Extrair dados da API
            main = data.get('main', {})
            weather = data.get('weather', [{}])[0]
            wind = data.get('wind', {})
            clouds = data.get('clouds', {})
            sys_info = data.get('sys', {})
            coord = data.get('coord', {})
            
            city_name = data.get('name', 'Unknown')
            
            return {
                'city_name': city_name,
                'country': sys_info.get('country', 'BR'),
                'region': self.config.CITIES_WITH_IDS.get(city_name, {}).get('region', 'Unknown'),
                'state': self.config.CITIES_WITH_IDS.get(city_name, {}).get('state', 'Unknown'),
                'latitude': coord.get('lat', 0.0),
                'longitude': coord.get('lon', 0.0),
                'temperature': main.get('temp', 0.0),
                'feels_like': main.get('feels_like', 0.0),
                'temp_min': main.get('temp_min', main.get('temp', 0.0)),
                'temp_max': main.get('temp_max', main.get('temp', 0.0)),
                'pressure': main.get('pressure', 0.0),
                'humidity': main.get('humidity', 0),
                'wind_speed': wind.get('speed', 0.0),
                'wind_direction': wind.get('deg', None),
                'weather_main': weather.get('main', 'Unknown'),
                'weather_description': weather.get('description', 'Unknown'),
                'cloudiness': clouds.get('all', 0),
                'visibility': data.get('visibility', None),
                'api_timestamp': datetime.fromtimestamp(data.get('dt', 0))
            }
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Erro API para {city}: {e}")
            self.stats['failed_calls'] += 1
            return None
        except Exception as e:
            print(f"❌ Erro processando {city}: {e}")
            self.stats['failed_calls'] += 1
            return None
    
    def save_weather_data(self, weather_data: Dict[str, Any]) -> bool:
        """Salva dados meteorológicos no banco."""
        try:
            with DatabaseManager(self.config.DATABASE_PATH) as cursor:
                cursor.execute("""
                    INSERT OR REPLACE INTO weather_data (
                        city_name, country, region, state, latitude, longitude,
                        temperature, feels_like, temp_min, temp_max,
                        pressure, humidity, wind_speed, wind_direction,
                        weather_main, weather_description, cloudiness, visibility,
                        api_timestamp
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    weather_data['city_name'], weather_data['country'],
                    weather_data['region'], weather_data['state'],
                    weather_data['latitude'], weather_data['longitude'],
                    weather_data['temperature'], weather_data['feels_like'],
                    weather_data['temp_min'], weather_data['temp_max'],
                    weather_data['pressure'], weather_data['humidity'],
                    weather_data['wind_speed'], weather_data['wind_direction'],
                    weather_data['weather_main'], weather_data['weather_description'],
                    weather_data['cloudiness'], weather_data['visibility'],
                    weather_data['api_timestamp']
                ))
                
                if cursor.rowcount > 0:
                    self.stats['records_inserted'] += 1
                    return True
                    
        except Exception as e:
            print(f"❌ Erro ao salvar dados de {weather_data['city_name']}: {e}")
            
        return False
    
    def collect_all_cities(self) -> List[Dict[str, Any]]:
        """Coleta dados de todas as capitais brasileiras usando método individual."""
        print("🌤️  COLETANDO DADOS METEOROLÓGICOS")
        print("=" * 50)
        
        start_time = time.time()
        collected_data = []
        total_cities = len(self.config.CITIES_WITH_IDS)
        progress = ProgressIndicator(total_cities, "Coletando dados")
        
        for i, (city_name, city_info) in enumerate(self.config.CITIES_WITH_IDS.items(), 1):
            try:
                city_query = f"{city_name},BR"
                weather_data = self.fetch_weather_data(city_query)
                
                if weather_data:
                    if self.save_weather_data(weather_data):
                        collected_data.append(weather_data)
                        progress.update(1, f"{city_name} ✅")
                    else:
                        progress.update(1, f"{city_name} ❌")
                else:
                    progress.update(1, f"{city_name} ❌")
                    
            except Exception as e:
                progress.update(1, f"{city_name} ❌")
                self.logger_manager.error(f"Erro ao coletar {city_name}: {e}")
            
            # Rate limiting entre cidades
            if i < len(self.config.CITIES_WITH_IDS):
                time.sleep(self.config.API_RATE_LIMIT)
        
        progress.complete(f"Coleta concluída: {len(collected_data)}/{total_cities} cidades")
        
        if len(collected_data) > 0:
            self.logger_manager.info(f"Coleta concluída: {len(collected_data)} cidades processadas")
        else:
            self.logger_manager.error("Coleta falhou: nenhuma cidade processada")
        
        return collected_data


# =============================================================================
# MOTOR DE ANÁLISE ESTATÍSTICA
# =============================================================================

class WeatherAnalytics:
    """
    Motor de análise estatística para dados meteorológicos.
    
    Executa análises estatísticas, comparações regionais e gera insights
    sobre padrões climáticos das capitais brasileiras.
    """
    
    def __init__(self, db_path: Path):
        self.db_path = db_path
    
    def generate_analysis(self) -> Dict[str, Any]:
        """Gera análise completa dos dados."""
        try:
            with DatabaseManager(self.db_path) as cursor:
                # Estatísticas básicas
                cursor.execute("SELECT COUNT(*) FROM weather_data")
                total_records = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(DISTINCT city_name) FROM weather_data")
                unique_cities = cursor.fetchone()[0]
                
                # Estatísticas climáticas
                cursor.execute("""
                    SELECT 
                        AVG(temperature) as avg_temp,
                        MIN(temperature) as min_temp,
                        MAX(temperature) as max_temp,
                        AVG(humidity) as avg_humidity,
                        AVG(pressure) as avg_pressure
                    FROM weather_data
                    WHERE collected_at >= datetime('now', '-1 hour')
                """)
                
                stats = cursor.fetchone()
                
                # Cidades mais quentes
                cursor.execute("""
                    SELECT city_name, temperature, weather_description, region
                    FROM weather_data
                    WHERE collected_at >= datetime('now', '-1 hour')
                    ORDER BY temperature DESC
                    LIMIT 5
                """)
                
                hottest_cities = cursor.fetchall()
                
                # Análise por região
                cursor.execute("""
                    SELECT region, AVG(temperature) as avg_temp, COUNT(*) as count
                    FROM weather_data
                    WHERE collected_at >= datetime('now', '-1 hour')
                    GROUP BY region
                    ORDER BY avg_temp DESC
                """)
                
                regional_analysis = cursor.fetchall()
                
                return {
                    'total_records': total_records,
                    'unique_cities': unique_cities,
                    'avg_temperature': round(stats[0], 1) if stats[0] else 0,
                    'min_temperature': stats[1],
                    'max_temperature': stats[2],
                    'avg_humidity': round(stats[3], 1) if stats[3] else 0,
                    'avg_pressure': round(stats[4], 1) if stats[4] else 0,
                    'hottest_cities': hottest_cities,
                    'regional_analysis': regional_analysis
                }
                
        except Exception as e:
            print(f"❌ Erro na análise: {e}")
            return {}


# =============================================================================
# SISTEMA DE VISUALIZAÇÃO DE DADOS
# =============================================================================

class WeatherVisualization:
    """
    Sistema de visualização de dados meteorológicos.
    
    Cria dashboards, gráficos ASCII e relatórios visuais para apresentar
    os dados meteorológicos de forma clara e profissional.
    """
    
    def __init__(self, db_path: Path):
        self.db_path = db_path
    
    def display_executive_dashboard(self, analysis: Dict[str, Any]):
        """Exibe dashboard executivo."""
        print("\n" + "═" * 100)
        print("📊   WEATHER ANALYTICS PLATFORM - DASHBOARD EXECUTIVO   📊")
        print("═" * 100)
        print("     🎯  Sistema Profissional de Análise Meteorológica Brasileira")
        print("     📊  Demonstração de Capacidades em Data Engineering")
        print("─" * 100)
        print("     🌤️  Dados Reais da OpenWeatherMap API  │  27 Capitais  │  Análise em Tempo Real")
        print("═" * 100)
        
        # Resumo Executivo
        print("\n🔹 RESUMO EXECUTIVO")
        print("─" * 50)
        print(f"📊  Total de Registros:  {analysis['total_records']}")
        print(f"🏙️  Cidades Analisadas:  {analysis['unique_cities']}")
        print(f"🌡️  Temperatura Média:   {analysis['avg_temperature']}°C")
        print(f"💧  Umidade Média:       {analysis['avg_humidity']}%")
        print(f"🌬️  Pressão Média:       {analysis['avg_pressure']} hPa")
        
        # Top Cidades Mais Quentes
        if analysis['hottest_cities']:
            print("\n🔹 TOP 5 CIDADES MAIS QUENTES")
            print("─" * 50)
            for i, (city, temp, desc, region) in enumerate(analysis['hottest_cities'], 1):
                print(f"   {i}. {city} ({region}): {temp}°C - {desc}")
        
        # Análise Regional
        if analysis['regional_analysis']:
            print("\n🔹 ANÁLISE REGIONAL")
            print("─" * 50)
            for region, avg_temp, count in analysis['regional_analysis']:
                print(f"   🌍 {region}: {avg_temp:.1f}°C ({count} cidades)")
        
        print("\n" + "═" * 100)
        print("🏆   RELATÓRIO GERADO COM SUCESSO   🏆")
        print("─" * 100)
        print("     📊  TECNOLOGIAS:  Python + SQLite + OpenWeatherMap API")
        print("     🎯  CAPACIDADES:  Data Engineering, ETL, Analytics, Visualization")
        print("     🌟  DESENVOLVIDO POR:  Roberto Carlos da Silva - Data Engineer")
        print("═" * 100)


# =============================================================================
# SISTEMA DE AGENDAMENTO
# =============================================================================

class SchedulerManager:
    """
    Gerencia agendamento de coletas automáticas.
    
    Permite configurar coletas automáticas de dados meteorológicos
    em intervalos regulares usando a biblioteca schedule.
    """
    
    def __init__(self, platform):
        self.platform = platform
        self.config = platform.config
        self.logger = platform.logger_manager  # Usar o logger da plataforma
        self.scheduler_running = False
        self.scheduler_thread = None
        self.daily_calls_count = 0
        self.last_reset_date = datetime.now().date()
        
    def get_daily_calls_count(self):
        """Obtém contagem de chamadas do dia atual."""
        today = datetime.now().date()
        
        # Reset contador se mudou o dia
        if today != self.last_reset_date:
            self.daily_calls_count = 0
            self.last_reset_date = today
        
        # Contar chamadas do banco de dados
        try:
            with DatabaseManager(self.config.DATABASE_PATH) as cursor:
                cursor.execute("""
                    SELECT COUNT(*) FROM weather_data 
                    WHERE DATE(collected_at) = ?
                """, (today,))
                self.daily_calls_count = cursor.fetchone()[0]
        except:
            self.daily_calls_count = 0
        
        return self.daily_calls_count
    
    def can_execute_collection(self):
        """Verifica se pode executar coleta respeitando limites."""
        daily_calls = self.get_daily_calls_count()
        max_safe_calls = int(self.config.DAILY_LIMIT_FREE * self.config.SAFETY_MARGIN)
        
        # Verificar se ainda há espaço para uma execução completa
        calls_needed = self.config.DAILY_LIMIT_CALLS_PER_CITY
        remaining_calls = max_safe_calls - daily_calls
        
        return remaining_calls >= calls_needed
    
    def get_remaining_calls(self):
        """Retorna número de chamadas restantes no dia."""
        daily_calls = self.get_daily_calls_count()
        max_safe_calls = int(self.config.DAILY_LIMIT_FREE * self.config.SAFETY_MARGIN)
        return max(0, max_safe_calls - daily_calls)
    
    def schedule_collection(self, interval_hours: int):
        """Agenda coleta automática com intervalo especificado."""
        if not self.can_execute_collection():
            print(f"⚠️  Limite diário próximo. Chamadas restantes: {self.get_remaining_calls()}")
            return False
        
        # Cancelar agendamento anterior se existir
        schedule.clear('weather_collection')
        
        # Agendar nova coleta
        schedule.every(interval_hours).hours.do(self._scheduled_collection).tag('weather_collection')
        
        print(f"✅ Coleta agendada para cada {interval_hours} horas")
        print(f"📊 Próxima execução: {schedule.next_run('weather_collection')}")
        print(f"📈 Chamadas restantes hoje: {self.get_remaining_calls()}")
        
        # Log da configuração
        self.logger.scheduler_info(f"Coleta agendada para cada {interval_hours} horas")
        self.logger.scheduler_info(f"Próxima execução: {schedule.next_run('weather_collection')}")
        self.logger.scheduler_info(f"Chamadas restantes: {self.get_remaining_calls()}")
        
        return True
    
    def schedule_collection_minutes(self, interval_minutes: int):
        """Agenda coleta automática com intervalo em minutos."""
        if not self.can_execute_collection():
            print(f"⚠️  Limite diário próximo. Chamadas restantes: {self.get_remaining_calls()}")
            return False
        
        # Cancelar agendamento anterior se existir
        schedule.clear('weather_collection')
        
        # Agendar nova coleta em minutos
        schedule.every(interval_minutes).minutes.do(self._scheduled_collection).tag('weather_collection')
        
        print(f"✅ Coleta agendada para cada {interval_minutes} minutos")
        print(f"📊 Próxima execução: {schedule.next_run('weather_collection')}")
        print(f"📈 Chamadas restantes hoje: {self.get_remaining_calls()}")
        
        # Log da configuração
        self.logger.scheduler_info(f"Coleta agendada para cada {interval_minutes} minutos")
        self.logger.scheduler_info(f"Próxima execução: {schedule.next_run('weather_collection')}")
        self.logger.scheduler_info(f"Chamadas restantes: {self.get_remaining_calls()}")
        
        return True
    
    def _scheduled_collection(self):
        """Executa coleta agendada."""
        timestamp = datetime.now().strftime('%H:%M:%S')
        
        # Log do início da execução (sempre no arquivo)
        self.logger.scheduler_info(f"Execução agendada iniciada às {timestamp}")
        
        if not self.can_execute_collection():
            self.logger.warning(f"Coleta cancelada - limite diário atingido. Restantes: {self.get_remaining_calls()}")
            return
        
        try:
            # Executar coleta
            self.logger.collection_info("Iniciando coleta automática de dados meteorológicos")
            
            collected_data = self.platform.etl.collect_all_cities()
            
            if collected_data:
                self.logger.collection_info(f"Coleta concluída com sucesso: {len(collected_data)} cidades")
                self.logger.scheduler_info(f"Chamadas restantes: {self.get_remaining_calls()}")
                
                # Log da próxima execução
                if schedule.get_jobs('weather_collection'):
                    next_run = schedule.next_run('weather_collection')
                    self.logger.scheduler_info(f"Próxima execução: {next_run.strftime('%d/%m/%Y %H:%M:%S')}")
            else:
                self.logger.error("Falha na coleta agendada - nenhum dado coletado")
                
        except Exception as e:
            self.logger.error(f"Erro na coleta agendada: {e}")
    
    def start_scheduler(self):
        """Inicia o scheduler em thread separada."""
        if self.scheduler_running:
            return
        
        self.scheduler_running = True
        self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.scheduler_thread.start()
        self.logger.scheduler_info("Scheduler iniciado em background")
    
    def stop_scheduler(self):
        """Para o scheduler."""
        self.scheduler_running = False
        schedule.clear('weather_collection')
        self.logger.scheduler_info("Scheduler parado")
    
    def _run_scheduler(self):
        """Loop principal do scheduler."""
        while self.scheduler_running:
            try:
                schedule.run_pending()
                time.sleep(60)  # Verificar a cada minuto
            except Exception as e:
                self.logger.error(f"Erro no scheduler: {e}")
                time.sleep(60)  # Continuar mesmo com erro
    
    def get_scheduler_status(self):
        """Retorna status do scheduler."""
        if not schedule.get_jobs('weather_collection'):
            return "❌ Nenhum agendamento ativo"
        
        next_run = schedule.next_run('weather_collection')
        return f"✅ Próxima execução: {next_run.strftime('%d/%m/%Y %H:%M:%S')}"


# =============================================================================
# PLATAFORMA PRINCIPAL
# =============================================================================

class WeatherAnalyticsPlatform:
    """
    Plataforma principal do sistema de análise meteorológica.
    
    Coordena todos os componentes do sistema: ETL, análise, visualização,
    agendamento e interface de usuário.
    """
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.config = Config()
        self.logger_manager = LoggerManager(self.config)  # Criar logger primeiro
        self.etl = WeatherETL(api_key, self.logger_manager)  # Passar referência do logger
        self.analytics = WeatherAnalytics(self.config.DATABASE_PATH)
        self.visualization = WeatherVisualization(self.config.DATABASE_PATH)
        self.scheduler = SchedulerManager(self)
    
    def run_complete_analysis(self) -> bool:
        """Executa análise completa do sistema."""
        # Logs de ação sempre aparecem para execução manual
        print("🚀 WEATHER ANALYTICS PLATFORM")
        print("=" * 60)
        print("Autor: Roberto Carlos da Silva")
        print("Sistema Profissional de Análise Meteorológica")
        print("=" * 60)
        
        try:
            # 1. Setup do banco
            if not self.etl.setup_database():
                return False
            
            # 2. Coletar dados
            collected_data = self.etl.collect_all_cities()
            
            if not collected_data:
                print("❌ Nenhum dado foi coletado")
                return False
            
            # 3. Gerar análise
            analysis = self.analytics.generate_analysis()
            
            if not analysis:
                print("❌ Falha na geração da análise")
                return False
            
            # 4. Exibir dashboard
            self.visualization.display_executive_dashboard(analysis)
            
            print(f"\n🎉 ANÁLISE COMPLETA EXECUTADA COM SUCESSO!")
            print(f"✅ {len(collected_data)} cidades processadas")
            print(f"✅ {self.etl.stats['records_inserted']} registros salvos")
            print(f"✅ Dashboard executivo gerado")
            
            return True
            
        except Exception as e:
            print(f"❌ Erro no sistema: {e}")
            return False


def get_api_key(api_manager: APIKeyManager = None) -> str:
    """Solicita API key do usuário com opção de armazenamento temporário."""
    print("🌤️ WEATHER ANALYTICS PLATFORM")
    print("=" * 60)
    print("Sistema Profissional de Análise Meteorológica")
    print("=" * 60)
    
    # Verificar variável de ambiente
    existing_key = os.getenv('OPENWEATHER_API_KEY')
    if existing_key:
        print("🔑 API key encontrada no ambiente!")
        use_existing = input(f"Usar API key existente? [S/n]: ").strip().lower()
        if use_existing in ['', 's', 'sim', 'y', 'yes']:
            return existing_key
    
    # Verificar API key temporária
    if api_manager and api_manager.has_temp_key():
        temp_key = api_manager.load_temp_key()
        if temp_key:
            print("🔑 API key temporária encontrada!")
            print(f"📄 Arquivo: {api_manager.temp_file}")
            use_temp = input(f"Usar API key temporária? [S/n]: ").strip().lower()
            if use_temp in ['', 's', 'sim', 'y', 'yes']:
                return temp_key
    
    print("\n🔑 CONFIGURAÇÃO DA API KEY")
    print("-" * 30)
    print("Para usar este sistema, você precisa de uma API key GRATUITA:")
    print("1. Acesse: https://openweathermap.org/api")
    print("2. Crie uma conta gratuita")
    print("3. Obtenha sua API key")
    print("4. Cole abaixo:")
    print()
    
    while True:
        api_key = input("🔑 Cole sua API key aqui: ").strip()
        
        if not api_key:
            print("❌ API key não pode estar vazia!")
            continue
            
        if len(api_key) < 10:
            print("❌ API key muito curta!")
            continue
        
        print(f"✅ API key inserida: {api_key[:8]}...{api_key[-4:]}")
        confirm = input("Confirmar? [S/n]: ").strip().lower()
        if confirm in ['', 's', 'sim', 'y', 'yes']:
            # Perguntar se deseja salvar temporariamente
            if api_manager:
                save_temp = input("💾 Salvar API key temporariamente para próxima sessão? [S/n]: ").strip().lower()
                if save_temp in ['', 's', 'sim', 'y', 'yes']:
                    if api_manager.save_temp_key(api_key):
                        print("✅ API key salva temporariamente!")
                    else:
                        print("⚠️  Não foi possível salvar API key temporariamente.")
            return api_key


# =============================================================================
# MENU INTERATIVO DO SISTEMA
# =============================================================================

class InteractiveMenu:
    """
    Menu interativo principal do sistema.
    
    Fornece interface de usuário para todas as funcionalidades do sistema,
    incluindo coleta de dados, análise, agendamento e configurações.
    """
    
    def __init__(self):
        self.api_key = None
        self.platform = None
        self.running = True
        self.api_manager = APIKeyManager()
    
    def display_banner(self):
        """Exibe banner principal do sistema."""
        print("\n" + " 🌤️ " * 12)
        print("    WEATHER ANALYTICS PLATFORM")
        print("    ==========================")
        print("    Sistema Profissional de Análise Meteorológica")
        print("    Data Engineering & Real-time Analytics")
        print("    👨‍💻 Roberto Carlos da Silva - Data Engineer")
        print("    📊 Demonstração de Capacidades Técnicas")
        print(" 🌤️ " * 12)
    
    def display_menu(self):
        """Exibe menu principal com status."""
        # Sempre exibir menu principal - é a interface principal do sistema
        
        print("\n📊 FUNCIONALIDADES DISPONÍVEIS:")
        print("=" * 35)
        
        # Status da API key
        api_status = "✅ Configurada" if self.api_key else "❌ Não configurada"
        print(f"🔑 API Key: {api_status}")
        
        # Status do scheduler
        if self.platform and self.platform.scheduler.scheduler_running:
            scheduler_status = "🟢 ATIVO"
            next_run = self.platform.scheduler.get_scheduler_status()
        else:
            scheduler_status = "🔴 INATIVO"
            next_run = "Nenhum agendamento"
        
        print(f"⏰ Scheduler: {scheduler_status}")
        print(f"📅 Próxima execução: {next_run}")
        
        # Status dos logs
        if self.platform:
            remaining = self.platform.scheduler.get_remaining_calls()
            print(f"📊 Chamadas restantes hoje: {remaining}")
        
        print("-" * 35)
        print("1️⃣  Executar Análise Meteorológica Completa")
        print("2️⃣  Visualizar Dados e Relatórios")
        print("3️⃣  Relatório Histórico do Banco de Dados")
        print("4️⃣  Configurar Chave API")
        print("5️⃣  Agendamento Automático de Coletas")
        print("6️⃣  Consultar Logs do Sistema")
        print("7️⃣  Gerenciar API Key Temporária")
        print("8️⃣  Sobre o Sistema e Capacidades Técnicas")
        print("0️⃣  Finalizar Sistema")
        print("=" * 35)
    
    def get_user_choice(self):
        """Obtém escolha do usuário."""
        timeout_count = 0
        while timeout_count < 5:  # Máximo 5 tentativas
            try:
                choice = input("🔢 Escolha uma opção (0-8): ").strip()
                if choice in ['0', '1', '2', '3', '4', '5', '6', '7', '8']:
                    return int(choice)
                else:
                    print("❌ Opção inválida! Escolha entre 0-8.")
                    timeout_count += 1
            except ValueError:
                print("❌ Digite apenas números!")
                timeout_count += 1
            except Exception as e:
                print(f"❌ Erro: {e}")
                timeout_count += 1
        
        print("⚠️  Muitas tentativas inválidas. Retornando ao menu...")
        return 0
    
    def ensure_api_key(self):
        """Garante que a API key está configurada."""
        if not self.api_key:
            print("\n🔑 API KEY NECESSÁRIA")
            print("-" * 25)
            print("Para executar análises meteorológicas, você precisa configurar sua API key.")
            configure = input("Deseja configurar agora? [S/n]: ").strip().lower()
            if configure in ['', 's', 'sim', 'y', 'yes']:
                self.api_key = get_api_key(self.api_manager)
                if self.api_key:
                    self.platform = WeatherAnalyticsPlatform(self.api_key)
                    return True
            return False
        return True
    
    def run_complete_analysis(self):
        """Executa análise meteorológica completa."""
        print("\n🚀 EXECUTANDO ANÁLISE METEOROLÓGICA COMPLETA")
        print("=" * 50)
        
        if not self.ensure_api_key():
            print("❌ API key não configurada. Operação cancelada.")
            return
        
        try:
            success = self.platform.run_complete_analysis()
            if success:
                print("\n✅ Análise completa executada com sucesso!")
            else:
                print("\n❌ Falha na execução da análise.")
        except Exception as e:
            print(f"\n❌ Erro durante a análise: {e}")
        
        # Retorno imediato ao menu
        print("\n⏸️  Retornando ao menu...")
        time.sleep(1)
    
    def show_current_data_report(self):
        """Exibe relatório dos dados atuais."""
        print("\n📊 RELATÓRIO DE DADOS ATUAIS")
        print("=" * 40)
        
        try:
            if not self.platform:
                if not self.ensure_api_key():
                    print("❌ Sistema não inicializado.")
                    return
            
            # Verificar se há dados recentes
            with DatabaseManager(self.platform.config.DATABASE_PATH) as cursor:
                cursor.execute("""
                    SELECT COUNT(*) FROM weather_data 
                    WHERE collected_at >= datetime('now', '-1 hour')
                """)
                recent_count = cursor.fetchone()[0]
                
                if recent_count == 0:
                    print("⚠️  Nenhum dado recente encontrado.")
                    print("💡 Execute a 'Análise Meteorológica Completa' primeiro.")
                    print("\n⏸️  Retornando ao menu...")
                    time.sleep(1)
                    return
            
            # Gerar análise dos dados atuais
            analysis = self.platform.analytics.generate_analysis()
            if analysis:
                self.platform.visualization.display_executive_dashboard(analysis)
            else:
                print("❌ Erro ao gerar análise dos dados atuais.")
            
            print("\n⏸️  Retornando ao menu...")
            time.sleep(1)
            
        except Exception as e:
            print(f"❌ Erro ao exibir relatório: {e}")
            print("\n⏸️  Retornando ao menu...")
            time.sleep(1)
    
    def show_historical_report(self):
        """Exibe relatório histórico completo do banco."""
        print("\n📈 RELATÓRIO HISTÓRICO COMPLETO")
        print("=" * 40)
        
        try:
            if not self.platform:
                # Tentar inicializar com API key existente
                existing_key = os.getenv('OPENWEATHER_API_KEY')
                if existing_key:
                    self.api_key = existing_key
                    self.platform = WeatherAnalyticsPlatform(self.api_key)
                else:
                    print("⚠️  Sistema não inicializado.")
                    print("💡 Configure uma API key primeiro.")
                    print("\n⏸️  Retornando ao menu...")
                    time.sleep(1)
                    return
            
            with DatabaseManager(self.platform.config.DATABASE_PATH) as cursor:
                # Estatísticas gerais do banco
                cursor.execute("SELECT COUNT(*) FROM weather_data")
                total_records = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(DISTINCT city_name) FROM weather_data")
                unique_cities = cursor.fetchone()[0]
                
                cursor.execute("SELECT MIN(collected_at), MAX(collected_at) FROM weather_data")
                date_range = cursor.fetchone()
                
                if total_records == 0:
                    print("📭 Banco de dados vazio.")
                    print("💡 Execute a 'Análise Meteorológica Completa' primeiro.")
                    print("\n⏸️  Retornando ao menu...")
                    time.sleep(1)
                    return
                
                print(f"📊 ESTATÍSTICAS GERAIS DO BANCO:")
                print(f"   📈 Total de Registros: {total_records}")
                print(f"   🏙️ Cidades Únicas: {unique_cities}")
                print(f"   📅 Período: {date_range[0]} a {date_range[1]}")
                
                # Análise histórica por região
                cursor.execute("""
                    SELECT region, 
                           COUNT(*) as total_records,
                           COUNT(DISTINCT city_name) as cities,
                           AVG(temperature) as avg_temp,
                           MIN(temperature) as min_temp,
                           MAX(temperature) as max_temp,
                           AVG(humidity) as avg_humidity
                    FROM weather_data 
                    GROUP BY region
                    ORDER BY avg_temp DESC
                """)
                
                regional_stats = cursor.fetchall()
                
                print(f"\n🌍 ANÁLISE HISTÓRICA POR REGIÃO:")
                print("-" * 50)
                for region, records, cities, avg_temp, min_temp, max_temp, avg_humidity in regional_stats:
                    print(f"📍 {region}:")
                    print(f"   📊 Registros: {records} | Cidades: {cities}")
                    print(f"   🌡️ Temperatura: {min_temp:.1f}°C a {max_temp:.1f}°C (média: {avg_temp:.1f}°C)")
                    print(f"   💧 Umidade Média: {avg_humidity:.1f}%")
                    print()
                
                # Top cidades históricas mais quentes
                cursor.execute("""
                    SELECT city_name, region, temperature, collected_at
                    FROM weather_data 
                    ORDER BY temperature DESC
                    LIMIT 10
                """)
                
                hottest_historical = cursor.fetchall()
                
                print(f"🔥 TOP 10 TEMPERATURAS HISTÓRICAS:")
                print("-" * 50)
                for i, (city, region, temp, timestamp) in enumerate(hottest_historical, 1):
                    print(f"   {i:2d}. {city} ({region}): {temp}°C - {timestamp}")
                
                # Evolução temporal
                cursor.execute("""
                    SELECT DATE(collected_at) as date, 
                           COUNT(*) as records,
                           AVG(temperature) as avg_temp
                    FROM weather_data 
                    GROUP BY DATE(collected_at)
                    ORDER BY date DESC
                    LIMIT 7
                """)
                
                daily_evolution = cursor.fetchall()
                
                print(f"\n📅 EVOLUÇÃO DOS ÚLTIMOS 7 DIAS:")
                print("-" * 50)
                for date, records, avg_temp in daily_evolution:
                    print(f"   📅 {date}: {records} registros | {avg_temp:.1f}°C média")
            
            print("\n⏸️  Retornando ao menu...")
            time.sleep(1)
            
        except Exception as e:
            print(f"❌ Erro ao exibir relatório histórico: {e}")
            print("\n⏸️  Retornando ao menu...")
            time.sleep(1)
    
    def configure_api_key(self):
        """Configura nova API key."""
        print("\n🔑 CONFIGURAÇÃO DE API KEY")
        print("=" * 30)
        
        new_key = get_api_key(self.api_manager)
        if new_key:
            self.api_key = new_key
            self.platform = WeatherAnalyticsPlatform(self.api_key)
            print("✅ API key configurada com sucesso!")
        else:
            print("❌ Configuração cancelada.")
        
        print("\n⏸️  Retornando ao menu...")
        time.sleep(1)
    
    def configure_scheduler(self):
        """Configura agendamento automático."""
        print("\n⏰ AGENDAMENTO AUTOMÁTICO DE COLETAS")
        print("=" * 45)
        
        if not self.platform:
            if not self.ensure_api_key():
                print("❌ Sistema não inicializado.")
                print("\n⏸️  Retornando ao menu em 3 segundos...")
                time.sleep(3)
                return
        
        # Mostrar status atual
        print("📊 STATUS ATUAL:")
        print(f"   📈 Chamadas hoje: {self.platform.scheduler.get_daily_calls_count()}")
        print(f"   📊 Chamadas restantes: {self.platform.scheduler.get_remaining_calls()}")
        print(f"   ⏰ Status: {self.platform.scheduler.get_scheduler_status()}")
        
        # Status visual do scheduler
        scheduler_status = "🟢 ATIVO" if self.platform.scheduler.scheduler_running else "🔴 INATIVO"
        print(f"\n🔧 OPÇÕES DE AGENDAMENTO - Status: {scheduler_status}")
        print("-" * 50)
        print("1️⃣  Configurar intervalo de coleta")
        print("2️⃣  Iniciar scheduler")
        print("3️⃣  Parar scheduler")
        print("4️⃣  Verificar limites de API")
        print("5️⃣  Visualizar logs do sistema")
        print("0️⃣  Voltar ao menu principal")
        
        timeout_count = 0
        while timeout_count < 10:  # Máximo 10 tentativas
            try:
                choice = input("\n🔢 Escolha uma opção (0-6): ").strip()
                if choice == '0':
                    break
                elif choice == '1':
                    self._configure_interval()
                elif choice == '2':
                    self._start_scheduler()
                elif choice == '3':
                    self._stop_scheduler()
                elif choice == '4':
                    self._check_api_limits()
                elif choice == '5':
                    self._show_system_logs()
                elif choice == '6':
                    self._monitor_scheduler()
                else:
                    print("❌ Opção inválida!")
                    timeout_count += 1
                
                # Repetir menu após cada ação
                print("\n" + "="*50)
                print("🔧 OPÇÕES DE AGENDAMENTO - Status:", 
                      "🟢 ATIVO" if self.platform.scheduler.scheduler_running else "🔴 INATIVO")
                print("-" * 50)
                print("1️⃣  Configurar intervalo de coleta")
                print("2️⃣  Iniciar scheduler")
                print("3️⃣  Parar scheduler")
                print("4️⃣  Verificar limites de API")
                print("5️⃣  Visualizar logs do sistema")
                print("6️⃣  Monitorar agendamento")
                print("0️⃣  Voltar ao menu principal")
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ Erro: {e}")
                timeout_count += 1
        
        print("\n⏸️  Retornando ao menu...")
        time.sleep(1)
    
    def _configure_interval(self):
        """Configura intervalo de coleta."""
        print("\n⏰ CONFIGURAR INTERVALO DE COLETA")
        print("-" * 35)
        
        print("📋 INTERVALOS DISPONÍVEIS:")
        print("\n🕐 EM MINUTOS:")
        print("1️⃣  A cada 15 minutos")
        print("2️⃣  A cada 30 minutos")
        print("3️⃣  A cada 45 minutos")
        print("\n🕐 EM HORAS:")
        print("4️⃣  A cada 1 hora")
        print("5️⃣  A cada 2 horas")
        print("6️⃣  A cada 3 horas")
        print("7️⃣  A cada 6 horas")
        print("8️⃣  A cada 12 horas")
        print("\n📅 EM DIAS:")
        print("9️⃣  A cada 24 horas (1 dia)")
        print("🔟 A cada 2 dias")
        print("1️⃣ 1️⃣  A cada 3 dias")
        print("1️⃣ 2️⃣  A cada 7 dias (1 semana)")
        print("\n⚙️ PERSONALIZADO:")
        print("1️⃣ 3️⃣  Intervalo personalizado")
        
        while True:
            try:
                choice = input("\n🔢 Escolha uma opção (1-13): ").strip()
                
                # Mapeamento de intervalos em minutos
                interval_map = {
                    '1': 15,    # 15 minutos
                    '2': 30,    # 30 minutos
                    '3': 45,    # 45 minutos
                    '4': 60,    # 1 hora
                    '5': 120,   # 2 horas
                    '6': 180,   # 3 horas
                    '7': 360,   # 6 horas
                    '8': 720,   # 12 horas
                    '9': 1440,  # 24 horas (1 dia)
                    '10': 2880, # 2 dias
                    '11': 4320, # 3 dias
                    '12': 10080 # 7 dias (1 semana)
                }
                
                if choice in interval_map:
                    interval_minutes = interval_map[choice]
                    break
                elif choice == '13':
                    print("\n⚙️ INTERVALO PERSONALIZADO:")
                    print("1️⃣  Em minutos")
                    print("2️⃣  Em horas")
                    print("3️⃣  Em dias")
                    
                    unit_choice = input("Escolha a unidade (1-3): ").strip()
                    
                    if unit_choice == '1':
                        interval_minutes = int(input("⏰ Digite o intervalo em minutos: "))
                    elif unit_choice == '2':
                        interval_minutes = int(input("⏰ Digite o intervalo em horas: ")) * 60
                    elif unit_choice == '3':
                        interval_minutes = int(input("⏰ Digite o intervalo em dias: ")) * 1440
                    else:
                        print("❌ Opção inválida!")
                        continue
                    
                    if interval_minutes < 1:
                        print("❌ Intervalo deve ser pelo menos 1 minuto!")
                        continue
                    break
                else:
                    print("❌ Opção inválida!")
                    
            except ValueError:
                print("❌ Digite apenas números!")
            except KeyboardInterrupt:
                return
        
        # Verificar limites antes de agendar
        if not self.platform.scheduler.can_execute_collection():
            print(f"⚠️  Limite diário próximo!")
            print(f"📊 Chamadas restantes: {self.platform.scheduler.get_remaining_calls()}")
            print("💡 Considere um intervalo maior ou aguarde o próximo dia.")
            return
        
        # Configurar agendamento
        success = self.platform.scheduler.schedule_collection_minutes(interval_minutes)
        if success:
            # Converter para formato legível
            if interval_minutes < 60:
                interval_text = f"{interval_minutes} minutos"
            elif interval_minutes < 1440:
                hours = interval_minutes // 60
                minutes = interval_minutes % 60
                if minutes == 0:
                    interval_text = f"{hours} hora{'s' if hours > 1 else ''}"
                else:
                    interval_text = f"{hours}h {minutes}min"
            else:
                days = interval_minutes // 1440
                hours = (interval_minutes % 1440) // 60
                if hours == 0:
                    interval_text = f"{days} dia{'s' if days > 1 else ''}"
                else:
                    interval_text = f"{days} dia{'s' if days > 1 else ''} e {hours}h"
            
            print(f"✅ Agendamento configurado: coleta a cada {interval_text}")
        else:
            print("❌ Falha ao configurar agendamento")
    
    def _start_scheduler(self):
        """Inicia o scheduler."""
        print("\n🚀 INICIANDO SCHEDULER")
        print("-" * 25)
        
        if not self.platform.scheduler.scheduler_running:
            self.platform.scheduler.start_scheduler()
            print("✅ Scheduler iniciado com sucesso!")
        else:
            print("⚠️  Scheduler já está em execução")
    
    def _stop_scheduler(self):
        """Para o scheduler."""
        print("\n⏹️  PARANDO SCHEDULER")
        print("-" * 20)
        
        if self.platform.scheduler.scheduler_running:
            self.platform.scheduler.stop_scheduler()
            print("✅ Scheduler parado com sucesso!")
        else:
            print("⚠️  Scheduler não está em execução")
    
    def _check_api_limits(self):
        """Verifica limites da API."""
        print("\n📊 VERIFICAÇÃO DE LIMITES DA API")
        print("-" * 35)
        
        daily_calls = self.platform.scheduler.get_daily_calls_count()
        remaining_calls = self.platform.scheduler.get_remaining_calls()
        max_calls = self.platform.config.DAILY_LIMIT_FREE
        safety_limit = int(max_calls * self.platform.config.SAFETY_MARGIN)
        
        print(f"📈 Chamadas realizadas hoje: {daily_calls}")
        print(f"📊 Limite diário total: {max_calls}")
        print(f"🛡️  Limite seguro (80%): {safety_limit}")
        print(f"📉 Chamadas restantes: {remaining_calls}")
        print(f"🏙️ Chamadas por execução: {self.platform.config.DAILY_LIMIT_CALLS_PER_CITY}")
        
        if remaining_calls >= self.platform.config.DAILY_LIMIT_CALLS_PER_CITY:
            print("✅ Pode executar coleta completa")
        else:
            print("⚠️  Limite próximo - não recomendado executar coleta")
    
    def _monitor_scheduler(self):
        """Monitora agendamento em tempo real com navegação contínua."""
        print("\n📊 MONITOR DE AGENDAMENTO")
        print("=" * 30)
        
        if not self.platform.scheduler.scheduler_running:
            print("⚠️  Scheduler não está ativo.")
            print("💡 Configure e inicie o scheduler primeiro.")
            return
        
        print("📋 OPÇÕES DE MONITORAMENTO:")
        print("1️⃣  Ver status atual do agendamento")
        print("2️⃣  Visualizar próximas execuções")
        print("3️⃣  Ver logs recentes")
        print("0️⃣  Voltar")
        
        timeout_count = 0
        while timeout_count < 10:  # Máximo 10 tentativas
            try:
                choice = input("\n🔢 Escolha uma opção (0-3): ").strip()
                
                if choice == '0':
                    break
                elif choice == '1':
                    self._show_scheduler_status()
                elif choice == '2':
                    self._show_next_executions()
                elif choice == '3':
                    self._show_recent_logs()
                else:
                    print("❌ Opção inválida!")
                    timeout_count += 1
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ Erro: {e}")
                timeout_count += 1
        
        print("\n📊 Monitor de agendamento encerrado.")
    
    
    def _show_recent_logs(self):
        """Mostra logs recentes do agendamento."""
        print("\n📋 LOGS RECENTES DO AGENDAMENTO")
        print("-" * 40)
        
        log_file = self.platform.config.LOG_FILE
        
        if not log_file.exists():
            print("📭 Nenhum arquivo de log encontrado.")
            return
        
        try:
            # Ler últimas 15 linhas do log relacionadas ao scheduler
            with open(log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                scheduler_lines = [line for line in lines if '[SCHEDULER]' in line or '[COLLECTION]' in line]
                recent_lines = scheduler_lines[-15:] if len(scheduler_lines) > 15 else scheduler_lines
            
            if not recent_lines:
                print("📭 Nenhum log de agendamento encontrado.")
                return
            
            print(f"📄 Arquivo: {log_file}")
            print(f"📊 Total de logs de agendamento: {len(scheduler_lines)}")
            print(f"📋 Exibindo últimos {len(recent_lines)} logs:")
            print("-" * 50)
            
            for line in recent_lines:
                print(line.strip())
                
        except Exception as e:
            print(f"❌ Erro ao ler logs: {e}")
    
    
    def _show_scheduler_status(self):
        """Mostra status detalhado do scheduler."""
        print("\n📊 STATUS DETALHADO DO SCHEDULER")
        print("-" * 40)
        
        scheduler_status = "🟢 ATIVO" if self.platform.scheduler.scheduler_running else "🔴 INATIVO"
        print(f"Status: {scheduler_status}")
        
        if self.platform.scheduler.scheduler_running:
            print(f"Próxima execução: {self.platform.scheduler.get_scheduler_status()}")
            print(f"Chamadas hoje: {self.platform.scheduler.get_daily_calls_count()}")
            print(f"Chamadas restantes: {self.platform.scheduler.get_remaining_calls()}")
        else:
            print("Nenhum agendamento ativo.")
    
    def _show_next_executions(self):
        """Mostra próximas execuções agendadas."""
        print("\n📅 PRÓXIMAS EXECUÇÕES AGENDADAS")
        print("-" * 40)
        
        if not schedule.get_jobs('weather_collection'):
            print("❌ Nenhum agendamento ativo.")
            return
        
        jobs = schedule.get_jobs('weather_collection')
        for i, job in enumerate(jobs, 1):
            next_run = job.next_run
            print(f"{i}. Próxima execução: {next_run.strftime('%d/%m/%Y às %H:%M:%S')}")
            print(f"   Intervalo: {job.interval} {job.unit}")
        
        print(f"\n📊 Total de agendamentos: {len(jobs)}")
    
    def _show_system_logs(self):
        """Exibe logs do sistema."""
        print("\n📋 LOGS DO SISTEMA")
        print("-" * 25)
        
        log_file = self.platform.config.LOG_FILE
        
        if not log_file.exists():
            print("📭 Nenhum arquivo de log encontrado.")
            return
        
        try:
            # Ler últimas 20 linhas do log
            with open(log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                recent_lines = lines[-20:] if len(lines) > 20 else lines
            
            print(f"📄 Arquivo: {log_file}")
            print(f"📊 Total de linhas: {len(lines)}")
            print(f"📋 Exibindo últimas {len(recent_lines)} linhas:")
            print("-" * 50)
            
            for line in recent_lines:
                print(line.strip())
                
        except Exception as e:
            print(f"❌ Erro ao ler logs: {e}")
    
    
    
    
    
    def query_logs(self):
        """Consulta estática de logs do sistema."""
        print("\n📋 CONSULTA DE LOGS DO SISTEMA")
        print("=" * 40)
        
        if not self.platform:
            if not self.ensure_api_key():
                print("❌ Sistema não inicializado.")
                print("\n⏸️  Retornando ao menu em 3 segundos...")
                time.sleep(3)
                return
        
        # Mostrar estatísticas dos logs
        stats = self.platform.logger_manager.get_log_stats()
        
        if "error" in stats:
            print(f"❌ Erro ao acessar logs: {stats['error']}")
            print("\n⏸️  Retornando ao menu em 3 segundos...")
            time.sleep(3)
            return
        
        print("📊 ESTATÍSTICAS DOS LOGS:")
        print(f"   📄 Total de linhas: {stats['total_lines']}")
        print(f"   💾 Tamanho do arquivo: {stats['file_size']} bytes")
        print(f"   📅 Última modificação: {stats['last_modified']}")
        
        print("\n📋 OPÇÕES DE CONSULTA:")
        print("1️⃣  Últimas 10 linhas")
        print("2️⃣  Últimas 25 linhas")
        print("3️⃣  Últimas 50 linhas")
        print("4️⃣  Últimas 100 linhas")
        print("5️⃣  Filtrar por data específica")
        print("6️⃣  Filtrar por tipo de log")
        print("0️⃣  Voltar ao menu principal")
        
        timeout_count = 0
        while timeout_count < 10:  # Máximo 10 tentativas
            try:
                choice = input("\n🔢 Escolha uma opção (0-6): ").strip()
                
                if choice == '0':
                    break
                elif choice == '1':
                    self._show_logs(10)
                elif choice == '2':
                    self._show_logs(25)
                elif choice == '3':
                    self._show_logs(50)
                elif choice == '4':
                    self._show_logs(100)
                elif choice == '5':
                    self._filter_logs_by_date()
                elif choice == '6':
                    self._filter_logs_by_type()
                else:
                    print("❌ Opção inválida!")
                    timeout_count += 1
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ Erro: {e}")
                timeout_count += 1
        
        print("\n⏸️  Retornando ao menu...")
        time.sleep(1)
    
    def _show_logs(self, lines: int):
        """Mostra últimas N linhas dos logs."""
        print(f"\n📋 ÚLTIMAS {lines} LINHAS DOS LOGS")
        print("=" * 50)
        
        logs = self.platform.logger_manager.get_logs(lines=lines)
        
        if not logs or logs == ["📭 Nenhum log encontrado."]:
            print("📭 Nenhum log encontrado.")
            return
        
        for i, log in enumerate(logs, 1):
            print(f"{i:3d}. {log}")
        
        print(f"\n📊 Total: {len(logs)} linhas exibidas")
        print("\n⏸️  Retornando ao menu de consulta...")
        time.sleep(1)
    
    def _filter_logs_by_date(self):
        """Filtra logs por data específica."""
        print("\n📅 FILTRAR LOGS POR DATA")
        print("=" * 30)
        
        date_input = input("Digite a data (formato: YYYY-MM-DD ou YYYY-MM): ").strip()
        
        if not date_input:
            print("❌ Data não informada.")
            return
        
        print(f"\n📋 LOGS FILTRADOS POR DATA: {date_input}")
        print("=" * 50)
        
        logs = self.platform.logger_manager.get_logs(lines=1000, date_filter=date_input)
        
        if not logs or logs == ["📭 Nenhum log encontrado."]:
            print("📭 Nenhum log encontrado para esta data.")
            return
        
        for i, log in enumerate(logs, 1):
            print(f"{i:3d}. {log}")
        
        print(f"\n📊 Total: {len(logs)} linhas encontradas")
        print("\n⏸️  Retornando ao menu de consulta...")
        time.sleep(1)
    
    def _filter_logs_by_type(self):
        """Filtra logs por tipo específico."""
        print("\n🏷️ FILTRAR LOGS POR TIPO")
        print("=" * 30)
        
        print("Tipos disponíveis:")
        print("1️⃣  SCHEDULER - Logs de agendamento")
        print("2️⃣  COLLECTION - Logs de coleta")
        print("3️⃣  ACTION - Logs de ações")
        print("4️⃣  ERROR - Logs de erro")
        print("5️⃣  INFO - Logs informativos")
        
        type_choice = input("Escolha o tipo (1-5): ").strip()
        
        type_mapping = {
            '1': 'SCHEDULER',
            '2': 'COLLECTION', 
            '3': 'ACTION',
            '4': 'ERROR',
            '5': 'INFO'
        }
        
        if type_choice not in type_mapping:
            print("❌ Tipo inválido.")
            return
        
        log_type = type_mapping[type_choice]
        
        print(f"\n📋 LOGS FILTRADOS POR TIPO: {log_type}")
        print("=" * 50)
        
        logs = self.platform.logger_manager.get_logs(lines=1000, date_filter=f"[{log_type}]")
        
        if not logs or logs == ["📭 Nenhum log encontrado."]:
            print(f"📭 Nenhum log encontrado para o tipo {log_type}.")
            return
        
        for i, log in enumerate(logs, 1):
            print(f"{i:3d}. {log}")
        
        print(f"\n📊 Total: {len(logs)} linhas encontradas")
        print("\n⏸️  Retornando ao menu de consulta...")
        time.sleep(1)
    
    def show_system_info(self):
        """Exibe informações sobre o sistema."""
        print("\nℹ️  SOBRE O SISTEMA E CAPACIDADES TÉCNICAS")
        print("=" * 50)
        
        print("🏗️ ARQUITETURA:")
        print("   • ETL Pipeline completo (Extract, Transform, Load)")
        print("   • Processamento em tempo real de dados meteorológicos")
        print("   • Banco de dados SQLite com índices otimizados")
        print("   • Sistema de visualização com ASCII art profissional")
        
        print("\n📊 FUNCIONALIDADES:")
        print("   • Coleta de dados de 27 capitais brasileiras")
        print("   • Análise estatística avançada")
        print("   • Dashboards executivos profissionais")
        print("   • Relatórios históricos e em tempo real")
        
        print("\n🛠️ TECNOLOGIAS:")
        print("   • Python 3.11+ com bibliotecas padrão")
        print("   • OpenWeatherMap API para dados meteorológicos")
        print("   • SQLite para persistência de dados")
        print("   • Requests para comunicação HTTP")
        
        print("\n🎯 CAPACIDADES DEMONSTRADAS:")
        print("   • Data Engineering e ETL")
        print("   • Análise estatística e visualização")
        print("   • Arquitetura de software enterprise")
        print("   • Tratamento robusto de erros")
        
        print("\n👨‍💻 DESENVOLVIDO POR:")
        print("   Roberto Carlos da Silva - Data Engineer")
        print("   GitHub: https://github.com/robertocarlos")
        
        print("\n⏸️  Retornando ao menu...")
        time.sleep(1)
    
    def manage_api_key(self):
        """Gerencia API key temporária."""
        print("\n🔑 GERENCIAMENTO DE API KEY TEMPORÁRIA")
        print("=" * 45)
        
        # Status atual
        if self.api_manager.has_temp_key():
            temp_key = self.api_manager.load_temp_key()
            if temp_key:
                print("📄 STATUS: API key temporária encontrada")
                print(f"🔑 Chave: {temp_key[:8]}...{temp_key[-4:]}")
                print(f"📁 Arquivo: {self.api_manager.temp_file}")
            else:
                print("❌ STATUS: Arquivo temporário corrompido")
        else:
            print("📭 STATUS: Nenhuma API key temporária encontrada")
        
        print("\n📋 OPÇÕES:")
        print("1️⃣  Salvar API key atual temporariamente")
        print("2️⃣  Carregar API key temporária")
        print("3️⃣  Remover API key temporária")
        print("4️⃣  Verificar status do arquivo")
        print("0️⃣  Voltar ao menu principal")
        
        timeout_count = 0
        while timeout_count < 5:
            try:
                choice = input("\n🔢 Escolha uma opção (0-4): ").strip()
                
                if choice == '0':
                    break
                elif choice == '1':
                    self._save_current_api_key()
                elif choice == '2':
                    self._load_temp_api_key()
                elif choice == '3':
                    self._remove_temp_api_key()
                elif choice == '4':
                    self._check_temp_file_status()
                else:
                    print("❌ Opção inválida!")
                    timeout_count += 1
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ Erro: {e}")
                timeout_count += 1
        
        print("\n⏸️  Retornando ao menu...")
        time.sleep(1)
    
    def _save_current_api_key(self):
        """Salva API key atual temporariamente."""
        if not self.api_key:
            print("❌ Nenhuma API key configurada no momento.")
            return
        
        if self.api_manager.save_temp_key(self.api_key):
            print("✅ API key atual salva temporariamente!")
            print(f"📁 Arquivo: {self.api_manager.temp_file}")
        else:
            print("❌ Erro ao salvar API key temporariamente.")
    
    def _load_temp_api_key(self):
        """Carrega API key temporária."""
        if not self.api_manager.has_temp_key():
            print("❌ Nenhuma API key temporária encontrada.")
            return
        
        temp_key = self.api_manager.load_temp_key()
        if temp_key:
            self.api_key = temp_key
            self.platform = WeatherAnalyticsPlatform(self.api_key)
            print("✅ API key temporária carregada com sucesso!")
            print(f"🔑 Chave: {temp_key[:8]}...{temp_key[-4:]}")
        else:
            print("❌ Erro ao carregar API key temporária.")
    
    def _remove_temp_api_key(self):
        """Remove API key temporária."""
        if not self.api_manager.has_temp_key():
            print("❌ Nenhuma API key temporária encontrada.")
            return
        
        confirm = input("⚠️  Tem certeza que deseja remover a API key temporária? [S/n]: ").strip().lower()
        if confirm in ['', 's', 'sim', 'y', 'yes']:
            if self.api_manager.remove_temp_key():
                print("✅ API key temporária removida com sucesso!")
            else:
                print("❌ Erro ao remover API key temporária.")
        else:
            print("❌ Operação cancelada.")
    
    def _check_temp_file_status(self):
        """Verifica status do arquivo temporário."""
        print("\n📊 STATUS DO ARQUIVO TEMPORÁRIO")
        print("-" * 35)
        
        if self.api_manager.has_temp_key():
            key_info = self.api_manager.get_key_info()
            temp_key = self.api_manager.load_temp_key()
            
            if temp_key and key_info.get("exists"):
                print(f"📄 Arquivo: {self.api_manager.temp_file}")
                print(f"📅 Existe: ✅ Sim")
                print(f"🔐 Criptografado: {'✅ Sim' if key_info.get('encrypted') else '❌ Não'}")
                print(f"🖥️  Sistema compatível: {'✅ Sim' if key_info.get('system_compatible') else '❌ Não'}")
                print(f"🔑 Chave: {temp_key[:8]}...{temp_key[-4:]}")
                print(f"📏 Tamanho: {len(temp_key)} caracteres")
                print(f"📅 Criado em: {key_info.get('created_at', 'N/A')}")
                print(f"🔒 Fingerprint: {key_info.get('fingerprint', 'N/A')}")
                
                # Verificar se é a mesma chave atual
                if self.api_key and self.api_key == temp_key:
                    print("🔄 Status: ✅ Mesma chave em uso")
                else:
                    print("🔄 Status: ⚠️  Diferente da chave atual")
            else:
                print("❌ Arquivo corrompido ou incompatível")
                if key_info.get("error"):
                    print(f"❌ Erro: {key_info['error']}")
        else:
            print("📭 Nenhum arquivo temporário encontrado")
    
    def cleanup_and_exit(self):
        """Limpa recursos e finaliza o sistema."""
        print("\n🔄 FINALIZANDO SISTEMA...")
        print("=" * 30)
        
        # Parar scheduler se estiver ativo
        if self.platform and self.platform.scheduler.scheduler_running:
            print("🔇 Parando scheduler...")
            self.platform.scheduler.stop_scheduler()
        
        if self.api_key:
            print("🗑️  LIMPEZA DE SESSÃO")
            print("=" * 25)
            print("A chave API foi armazenada temporariamente durante esta sessão.")
            
            # Verificar se existe arquivo temporário
            if self.api_manager.has_temp_key():
                key_info = self.api_manager.get_key_info()
                print(f"📄 Arquivo temporário encontrado: {self.api_manager.temp_file}")
                print(f"🔐 Criptografado: {'✅ Sim' if key_info.get('encrypted') else '❌ Não'}")
                print(f"🖥️  Sistema compatível: {'✅ Sim' if key_info.get('system_compatible') else '❌ Não'}")
                
                remove_key = input("Deseja remover a chave API salva? (S/n): ").strip().lower()
                
                if remove_key in ['', 's', 'sim', 'y', 'yes']:
                    if self.api_manager.remove_temp_key():
                        print("🗑️  Chave API removida do arquivo temporário.")
                        # Limpar também arquivos de criptografia
                        self.api_manager.crypto.cleanup()
                        print("🔐 Arquivos de criptografia removidos.")
                    else:
                        print("⚠️  Erro ao remover arquivo temporário.")
                else:
                    print("📝 Chave API mantida para próxima sessão.")
            else:
                print("📝 Nenhum arquivo temporário encontrado.")
        
        print("\n👋 Obrigado por avaliar o Weather Analytics Platform!")
        print("📊 Sistema desenvolvido por Roberto Carlos da Silva")
        print("💼 Demonstração completa de capacidades em Data Engineering")
        
        self.running = False
    
    def run(self):
        """Executa o sistema de menu interativo."""
        # Sempre exibir banner inicial
        print("\n" + " 🌤️ " * 12)
        print("    WEATHER ANALYTICS PLATFORM")
        print("    ==========================")
        print("    Sistema Profissional de Análise Meteorológica")
        print("    Data Engineering & Real-time Analytics")
        print("    👨‍💻 Roberto Carlos da Silva - Data Engineer")
        print("    📊 Demonstração de Capacidades Técnicas")
        print(" 🌤️ " * 12)
        
        while self.running:
            self.display_menu()
            choice = self.get_user_choice()
            
            if choice == 1:
                self.run_complete_analysis()
            elif choice == 2:
                self.show_current_data_report()
            elif choice == 3:
                self.show_historical_report()
            elif choice == 4:
                self.configure_api_key()
            elif choice == 5:
                self.configure_scheduler()
            elif choice == 6:
                self.query_logs()
            elif choice == 7:
                self.manage_api_key()
            elif choice == 8:
                self.show_system_info()
            elif choice == 0:
                self.cleanup_and_exit()
        
        return True


# =============================================================================
# FUNÇÃO PRINCIPAL
# =============================================================================

def main():
    """
    Função principal do sistema.
    
    Inicializa a plataforma, solicita API key se necessário e inicia
    o menu interativo para o usuário.
    """
    try:
        menu_system = InteractiveMenu()
        success = menu_system.run()
        return success
        
    except KeyboardInterrupt:
        print("\n⏹️  Execução cancelada pelo usuário.")
        return False
    except Exception as e:
        print(f"\n❌ Erro inesperado: {e}")
        return False


# =============================================================================
# EXECUÇÃO DO SISTEMA
# =============================================================================

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
