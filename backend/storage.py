"""
S3 storage module for user data with client-side encryption
Manages per-user folder structure: users/{user_id}/resumes/, /logos/, /config.encrypted
"""
import os
import boto3
from botocore.exceptions import ClientError
from typing import Optional, List, Dict
from encryption import encrypt_data, decrypt_data
import json

# S3 Configuration from environment
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_S3_BUCKET_NAME = os.getenv("AWS_S3_BUCKET_NAME")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

class S3Storage:
    """S3 storage client with encryption support"""
    
    def __init__(self):
        self.bucket_name = AWS_S3_BUCKET_NAME
        self.available = False
        
        if not all([AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_S3_BUCKET_NAME]):
            print("⚠️  S3 credentials not configured. Running with local storage fallback.")
            self.client = None
            return
        
        try:
            self.client = boto3.client(
                's3',
                aws_access_key_id=AWS_ACCESS_KEY_ID,
                aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
                region_name=AWS_REGION
            )
            # Test connection
            self.client.head_bucket(Bucket=self.bucket_name)
            self.available = True
            print(f"✅ S3 connected: {self.bucket_name}")
        except ClientError as e:
            print(f"⚠️  S3 connection failed: {e}. Using local storage.")
            self.client = None
    
    def _get_user_path(self, user_id: str, file_type: str, filename: str) -> str:
        """Generate S3 key path for user file"""
        return f"users/{user_id}/{file_type}/{filename}"
    
    def upload_file(self, user_id: str, file_type: str, filename: str, 
                    content: bytes, encrypt: bool = False) -> bool:
        """
        Upload file to user's S3 folder with optional encryption.
        
        Args:
            user_id: User identifier
            file_type: 'resumes', 'logos', or 'config'
            filename: Name of file
            content: File content bytes
            encrypt: Whether to encrypt before upload
        
        Returns:
            True if successful
        """
        if not self.available:
            return self._upload_local_fallback(user_id, file_type, filename, content)
        
        try:
            # Encrypt if requested
            if encrypt:
                content = encrypt_data(content, user_id)
            
            s3_key = self._get_user_path(user_id, file_type, filename)
            
            self.client.put_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=content,
                ServerSideEncryption='AES256'  # Additional S3-level encryption
            )
            print(f"📤 Uploaded to S3: {s3_key}")
            return True
        
        except ClientError as e:
            print(f"S3 upload error: {e}")
            raise Exception(f"Failed to upload to S3: {str(e)}")
    
    def download_file(self, user_id: str, file_type: str, filename: str, 
                      decrypt: bool = False) -> Optional[bytes]:
        """
        Download file from user's S3 folder with optional decryption.
        
        Args:
            user_id: User identifier
            file_type: 'resumes', 'logos', or 'config'
            filename: Name of file
            decrypt: Whether to decrypt after download
        
        Returns:
            File content bytes, or None if not found
        """
        if not self.available:
            return self._download_local_fallback(user_id, file_type, filename)
        
        try:
            s3_key = self._get_user_path(user_id, file_type, filename)
            
            response = self.client.get_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            content = response['Body'].read()
            
            # Decrypt if requested
            if decrypt:
                content = decrypt_data(content, user_id)
            
            print(f"📥 Downloaded from S3: {s3_key}")
            return content
        
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                return None
            print(f"S3 download error: {e}")
            raise Exception(f"Failed to download from S3: {str(e)}")
    
    def list_user_files(self, user_id: str, file_type: str) -> List[str]:
        """
        List all files in user's folder.
        
        Args:
            user_id: User identifier
            file_type: 'resumes', 'logos', or 'config'
        
        Returns:
            List of filenames (without path prefix)
        """
        if not self.available:
            return self._list_local_fallback(user_id, file_type)
        
        try:
            prefix = f"users/{user_id}/{file_type}/"
            
            response = self.client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix
            )
            
            if 'Contents' not in response:
                return []
            
            # Extract filenames without prefix
            files = []
            for obj in response['Contents']:
                filename = obj['Key'].replace(prefix, '')
                if filename:  # Skip empty (folder itself)
                    files.append(filename)
            
            return files
        
        except ClientError as e:
            print(f"S3 list error: {e}")
            return []
    
    def delete_file(self, user_id: str, file_type: str, filename: str) -> bool:
        """
        Delete file from user's S3 folder.
        
        Returns:
            True if successful
        """
        if not self.available:
            return self._delete_local_fallback(user_id, file_type, filename)
        
        try:
            s3_key = self._get_user_path(user_id, file_type, filename)
            
            self.client.delete_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            print(f"🗑️  Deleted from S3: {s3_key}")
            return True
        
        except ClientError as e:
            print(f"S3 delete error: {e}")
            raise Exception(f"Failed to delete from S3: {str(e)}")
    
    # Local fallback methods (for development without S3)
    def _upload_local_fallback(self, user_id: str, file_type: str, filename: str, content: bytes) -> bool:
        """Fallback to local filesystem if S3 unavailable"""
        local_path = f"users_local/{user_id}/{file_type}"
        os.makedirs(local_path, exist_ok=True)
        
        filepath = os.path.join(local_path, filename)
        with open(filepath, 'wb') as f:
            f.write(content)
        print(f"💾 Saved locally: {filepath}")
        return True
    
    def _download_local_fallback(self, user_id: str, file_type: str, filename: str) -> Optional[bytes]:
        """Fallback to local filesystem if S3 unavailable"""
        filepath = f"users_local/{user_id}/{file_type}/{filename}"
        
        if not os.path.exists(filepath):
            return None
        
        with open(filepath, 'rb') as f:
            return f.read()
    
    def _list_local_fallback(self, user_id: str, file_type: str) -> List[str]:
        """Fallback to local filesystem if S3 unavailable"""
        dirpath = f"users_local/{user_id}/{file_type}"
        
        if not os.path.exists(dirpath):
            return []
        
        return os.listdir(dirpath)
    
    def _delete_local_fallback(self, user_id: str, file_type: str, filename: str) -> bool:
        """Fallback to local filesystem if S3 unavailable"""
        filepath = f"users_local/{user_id}/{file_type}/{filename}"
        
        if os.path.exists(filepath):
            os.remove(filepath)
            return True
        return False


# Global storage instance
_storage = None

def get_storage() -> S3Storage:
    """Get the global S3 storage instance"""
    global _storage
    if _storage is None:
        _storage = S3Storage()
    return _storage
