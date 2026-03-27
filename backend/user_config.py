"""
User configuration management with encrypted storage in S3
Manages LLM API keys, model preferences, and user settings
"""
import json
from typing import Optional, Dict
from storage import get_storage
from encryption import encrypt_data, decrypt_data


class UserConfig:
    """User configuration model"""
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.llm_api_key: Optional[str] = None
        self.llm_provider: str = "gemini"
        self.llm_model: str = "gemini-2.5-pro"
        self.preferences: Dict = {}
    
    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "llm_api_key": self.llm_api_key,
            "llm_provider": self.llm_provider,
            "llm_model": self.llm_model,
            "preferences": self.preferences
        }
    
    @staticmethod
    def from_dict(data: dict) -> 'UserConfig':
        config = UserConfig(data["user_id"])
        config.llm_api_key = data.get("llm_api_key")
        config.llm_provider = data.get("llm_provider", "gemini")
        config.llm_model = data.get("llm_model", "gemini-2.5-pro")
        config.preferences = data.get("preferences", {})
        return config


def get_user_config(user_id: str) -> UserConfig:
    """
    Retrieve user configuration from encrypted S3 storage.
    Returns default config if none exists.
    """
    storage = get_storage()
    
    try:
        # Download encrypted config from S3
        encrypted_content = storage.download_file(
            user_id=user_id,
            file_type="config",
            filename="user_config.encrypted",
            decrypt=False  # We'll decrypt manually
        )
        
        if not encrypted_content:
            # No config exists, return default
            return UserConfig(user_id)
        
        # Decrypt the config
        decrypted_json = decrypt_data(encrypted_content, user_id)
        config_data = json.loads(decrypted_json.decode('utf-8'))
        
        return UserConfig.from_dict(config_data)
    
    except Exception as e:
        print(f"Error loading user config for {user_id}: {e}")
        # Return default config on error
        return UserConfig(user_id)


def update_user_config(user_id: str, config: UserConfig) -> bool:
    """
    Save user configuration to encrypted S3 storage.
    
    Returns:
        True if successful
    """
    storage = get_storage()
    
    try:
        # Convert to JSON
        config_json = json.dumps(config.to_dict(), indent=2)
        
        # Encrypt the entire config
        encrypted_content = encrypt_data(config_json, user_id)
        
        # Upload to S3
        success = storage.upload_file(
            user_id=user_id,
            file_type="config",
            filename="user_config.encrypted",
            content=encrypted_content,
            encrypt=False  # Already encrypted
        )
        
        if success:
            print(f"✅ Saved encrypted config for user {user_id}")
        
        return success
    
    except Exception as e:
        print(f"Error saving user config for {user_id}: {e}")
        raise Exception(f"Failed to save user config: {str(e)}")


def update_user_llm_config(user_id: str, api_key: Optional[str] = None, 
                           provider: Optional[str] = None, 
                           model: Optional[str] = None) -> UserConfig:
    """
    Update specific LLM configuration fields for a user.
    
    Returns:
        Updated UserConfig object
    """
    # Get existing config
    config = get_user_config(user_id)
    
    # Update fields if provided
    if api_key is not None:
        config.llm_api_key = api_key
    if provider is not None:
        config.llm_provider = provider
    if model is not None:
        config.llm_model = model
    
    # Save updated config
    update_user_config(user_id, config)
    
    return config


def delete_user_config(user_id: str) -> bool:
    """Delete user configuration from S3"""
    storage = get_storage()
    
    try:
        return storage.delete_file(
            user_id=user_id,
            file_type="config",
            filename="user_config.encrypted"
        )
    except Exception as e:
        print(f"Error deleting user config for {user_id}: {e}")
        return False
