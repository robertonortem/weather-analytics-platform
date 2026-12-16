"""
Segurança da Informação e gestão de credenciais sensíveis.

Implementa criptografia Fernet (AES-128 CBC + HMAC-SHA256) com derivação
PBKDF2-HMAC-SHA256 (100.000 iterações) vinculada ao fingerprint local.
"""

from __future__ import annotations

import base64
import getpass
import hashlib
import json
import platform
import secrets
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class SecureCrypto:
    """Criptografia simétrica autenticada para credenciais locais."""

    PBKDF2_ITERATIONS = 100_000

    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = Path(base_dir) if base_dir else Path(".")
        self.salt_file = self.base_dir / "crypto_salt.bin"
        self.key_file = self.base_dir / "crypto_key.bin"
        self.salt: Optional[bytes] = None
        self.key: Optional[bytes] = None
        self.cipher: Optional[Fernet] = None
        self._initialize_crypto()

    def _initialize_crypto(self) -> None:
        """Gera ou carrega salt de 32 bytes e deriva chave PBKDF2-HMAC-SHA256."""
        self.base_dir.mkdir(parents=True, exist_ok=True)
        if self.salt_file.exists():
            self.salt = self.salt_file.read_bytes()
        else:
            self.salt = secrets.token_bytes(32)
            self.salt_file.write_bytes(self.salt)

        system_info = self._get_system_fingerprint()
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=self.salt,
            iterations=self.PBKDF2_ITERATIONS,
        )
        self.key = base64.urlsafe_b64encode(kdf.derive(system_info.encode("utf-8")))
        self.cipher = Fernet(self.key)

    def _get_system_fingerprint(self) -> str:
        """Fingerprint determinístico do host local para vincular credenciais."""
        try:
            system_data = (
                f"{platform.node()}{platform.system()}"
                f"{platform.machine()}{getpass.getuser()}"
            )
            return hashlib.sha256(system_data.encode("utf-8")).hexdigest()
        except Exception:
            return "default_fingerprint_weather_analytics_platform"

    def encrypt_data(self, data: str) -> str:
        """Criptografa texto sensível com AES-128 + HMAC-SHA256."""
        if not self.cipher:
            raise RuntimeError("Sistema de criptografia não inicializado.")
        encrypted_data = self.cipher.encrypt(data.encode("utf-8"))
        return base64.urlsafe_b64encode(encrypted_data).decode("utf-8")

    def decrypt_data(self, encrypted_data: str) -> str:
        """Descriptografa payload validando integridade HMAC."""
        if not self.cipher:
            raise RuntimeError("Sistema de criptografia não inicializado.")
        try:
            decoded_data = base64.urlsafe_b64decode(encrypted_data.encode("utf-8"))
            decrypted_data = self.cipher.decrypt(decoded_data)
            return decrypted_data.decode("utf-8")
        except (InvalidToken, ValueError) as exc:
            raise ValueError(f"Falha ao descriptografar ou payload adulterado: {exc}") from exc

    def cleanup(self) -> None:
        """Remove artefatos locais de salt/chave."""
        for artifact in (self.salt_file, self.key_file):
            if artifact.exists():
                artifact.unlink()


class APIKeyManager:
    """Armazenamento temporário criptografado de API keys com validação de host."""

    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = Path(base_dir) if base_dir else Path(".")
        self.temp_file = self.base_dir / "temp_api_key.enc"
        self.metadata_file = self.base_dir / "api_key_metadata.json"
        self.crypto = SecureCrypto(base_dir=self.base_dir)

    def save_temp_key(self, api_key: str) -> bool:
        """Salva API key criptografada acompanhada de metadados de auditoria."""
        try:
            self.base_dir.mkdir(parents=True, exist_ok=True)
            encrypted_key = self.crypto.encrypt_data(api_key)
            self.temp_file.write_text(encrypted_key, encoding="utf-8")

            metadata = {
                "created_at": datetime.now().isoformat(),
                "key_length": len(api_key),
                "encrypted": True,
                "algorithm": "Fernet(AES-128-CBC+HMAC-SHA256)/PBKDF2-100k",
                "system_fingerprint": self.crypto._get_system_fingerprint()[:16] + "...",
            }
            self.metadata_file.write_text(
                json.dumps(metadata, indent=2), encoding="utf-8"
            )
            return True
        except Exception as exc:
            print(f"❌ Erro ao salvar API key criptografada: {exc}")
            return False

    def load_temp_key(self) -> Optional[str]:
        """Carrega API key temporária validando compatibilidade do host."""
        try:
            if not self.temp_file.exists():
                return None

            if self.metadata_file.exists():
                metadata = json.loads(self.metadata_file.read_text(encoding="utf-8"))
                current_fp = self.crypto._get_system_fingerprint()[:16] + "..."
                if metadata.get("system_fingerprint") != current_fp:
                    self.remove_temp_key()
                    return None

            encrypted_key = self.temp_file.read_text(encoding="utf-8").strip()
            return self.crypto.decrypt_data(encrypted_key)
        except Exception:
            self.remove_temp_key()
            return None

    def remove_temp_key(self) -> bool:
        """Remove arquivos de credencial temporária."""
        removed = False
        for artifact in (self.temp_file, self.metadata_file):
            if artifact.exists():
                artifact.unlink()
                removed = True
        return removed

    def has_temp_key(self) -> bool:
        return self.temp_file.exists() and self.metadata_file.exists()

    def get_key_info(self) -> Dict[str, Any]:
        if not self.has_temp_key():
            return {"exists": False}
        try:
            metadata = json.loads(self.metadata_file.read_text(encoding="utf-8"))
            current_fp = self.crypto._get_system_fingerprint()[:16] + "..."
            return {
                "exists": True,
                "created_at": metadata.get("created_at"),
                "key_length": metadata.get("key_length"),
                "encrypted": metadata.get("encrypted", False),
                "algorithm": metadata.get("algorithm", "Fernet"),
                "system_compatible": metadata.get("system_fingerprint") == current_fp,
                "fingerprint": current_fp,
            }
        except Exception as exc:
            return {"exists": False, "error": str(exc)}
