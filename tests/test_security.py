"""Testes de segurança: criptografia Fernet (AES-128 + HMAC-SHA256) e cofre de API keys."""

import pytest

from weather_analytics.security import APIKeyManager, SecureCrypto


def test_secure_crypto_roundtrip_and_tamper_detection(tmp_path):
    crypto = SecureCrypto(base_dir=tmp_path)
    secret = "owm_test_key_9876543210abcdef"
    encrypted = crypto.encrypt_data(secret)

    assert encrypted != secret
    assert secret not in encrypted
    assert crypto.decrypt_data(encrypted) == secret

    # Adulteração do ciphertext deve falhar na verificação HMAC
    tampered = encrypted[:-4] + ("AAAA" if not encrypted.endswith("AAAA") else "BBBB")
    with pytest.raises(ValueError):
        crypto.decrypt_data(tampered)


def test_api_key_manager_isolated_lifecycle(tmp_path):
    manager = APIKeyManager(base_dir=tmp_path)
    assert manager.has_temp_key() is False

    assert manager.save_temp_key("test_api_key_secret_12345") is True
    assert manager.has_temp_key() is True

    info = manager.get_key_info()
    assert info["exists"] is True
    assert info["encrypted"] is True
    assert info["system_compatible"] is True

    assert manager.load_temp_key() == "test_api_key_secret_12345"
    assert manager.remove_temp_key() is True
    assert manager.has_temp_key() is False
