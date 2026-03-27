"""
Encryption module for securing sensitive user data (API keys, credentials)
Uses Fernet symmetric encryption with per-user derived keys
"""
import os
import hashlib
from cryptography.fernet import Fernet
from typing import Union
import base64

# Master encryption key from environment (must be 32 bytes base64-encoded)
MASTER_KEY = os.getenv("ENCRYPTION_MASTER_KEY")

if not MASTER_KEY:
    print("⚠️  WARNING: ENCRYPTION_MASTER_KEY not set. Using insecure default for development.")
    # Generate a consistent key for development (DO NOT USE IN PRODUCTION)
    MASTER_KEY = base64.urlsafe_b64encode(b"dev_master_key_32_bytes_long!").decode()


def _derive_user_key(user_id: str) -> bytes:
    """
    Derive a per-user encryption key from master key + user_id.
    This ensures each user's data is encrypted with a unique key.
    """
    combined = f"{MASTER_KEY}:{user_id}".encode('utf-8')
    derived = hashlib.sha256(combined).digest()
    return base64.urlsafe_b64encode(derived)


def encrypt_data(data: Union[str, bytes], user_id: str) -> bytes:
    """
    Encrypt data for a specific user.
    """
    if not user_id or not user_id.strip():
        raise ValueError("user_id cannot be empty")
    
    if not data:
        raise ValueError("data cannot be empty")
    
    try:
        if isinstance(data, str):
            data = data.encode('utf-8')
        
        user_key = _derive_user_key(user_id)
        cipher = Fernet(user_key)
        encrypted = cipher.encrypt(data)
        return encrypted
    
    except Exception as e:
        print(f"Encryption error for user {user_id}: {str(e)}")
        raise Exception(f"Failed to encrypt data: {str(e)}")


def decrypt_data(encrypted_data: bytes, user_id: str) -> bytes:
    """
    Decrypt data for a specific user.
    """
    if not user_id or not user_id.strip():
        raise ValueError("user_id cannot be empty")
    
    if not encrypted_data:
        raise ValueError("encrypted_data cannot be empty")
    
    try:
        user_key = _derive_user_key(user_id)
        cipher = Fernet(user_key)
        decrypted = cipher.decrypt(encrypted_data)
        return decrypted
    
    except Exception as e:
        print(f"Decryption error for user {user_id}: {str(e)}")
        raise Exception(f"Failed to decrypt data: {str(e)}")


def encrypt_string(data: str, user_id: str) -> str:
    """Convenience method to encrypt a string and return base64-encoded string."""
    encrypted_bytes = encrypt_data(data, user_id)
    return base64.urlsafe_b64encode(encrypted_bytes).decode('utf-8')


def decrypt_string(encrypted_str: str, user_id: str) -> str:
    """Convenience method to decrypt a base64-encoded string."""
    encrypted_bytes = base64.urlsafe_b64decode(encrypted_str.encode('utf-8'))
    decrypted_bytes = decrypt_data(encrypted_bytes, user_id)
    return decrypted_bytes.decode('utf-8')
