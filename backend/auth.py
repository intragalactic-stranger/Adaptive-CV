"""
Authentication module with OAuth 2.0 support for Microsoft and Google
JWT token generation/validation and session management
"""
import os
import json
from datetime import datetime, timedelta
from typing import Optional, Dict
import jwt
import httpx
from fastapi import HTTPException, Request, Response
from fastapi.security import HTTPBearer
from functools import wraps
from cache import get_cache
import secrets

# Environment configuration
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-secret-change-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

MICROSOFT_CLIENT_ID = os.getenv("MICROSOFT_CLIENT_ID")
MICROSOFT_CLIENT_SECRET = os.getenv("MICROSOFT_CLIENT_SECRET")
MICROSOFT_TENANT_ID = os.getenv("MICROSOFT_TENANT_ID", "common")
MICROSOFT_REDIRECT_URI = os.getenv("MICROSOFT_REDIRECT_URI", "http://localhost:8000/auth/callback/microsoft")

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/callback/google")

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

security = HTTPBearer(auto_error=False)


class User:
    """User model stored in Redis"""
    def __init__(self, user_id: str, email: str, oauth_provider: str, oauth_id: str):
        self.user_id = user_id
        self.email = email
        self.oauth_provider = oauth_provider
        self.oauth_id = oauth_id
        self.created_at = datetime.utcnow().isoformat()
    
    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "email": self.email,
            "oauth_provider": self.oauth_provider,
            "oauth_id": self.oauth_id,
            "created_at": self.created_at
        }
    
    @staticmethod
    def from_dict(data: dict) -> 'User':
        user = User(
            user_id=data["user_id"],
            email=data["email"],
            oauth_provider=data["oauth_provider"],
            oauth_id=data["oauth_id"]
        )
        user.created_at = data.get("created_at", datetime.utcnow().isoformat())
        return user


def create_jwt_token(user: User) -> str:
    """Create JWT token for user"""
    expiration = datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS)
    
    payload = {
        "user_id": user.user_id,
        "email": user.email,
        "oauth_provider": user.oauth_provider,
        "exp": expiration
    }
    
    token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return token


def verify_jwt_token(token: str) -> Optional[Dict]:
    """Verify JWT token and return payload"""
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def get_or_create_user(email: str, oauth_provider: str, oauth_id: str) -> User:
    """Get existing user or create new one in Redis"""
    cache = get_cache()
    
    # Try to get user by OAuth ID
    user_key = f"user:oauth:{oauth_provider}:{oauth_id}"
    
    if cache.is_available:
        cached_user = cache._client.get(user_key)
        if cached_user:
            user_data = json.loads(cached_user.decode('utf-8'))
            return User.from_dict(user_data)
    
    # Create new user
    user_id = f"{oauth_provider}_{oauth_id}"
    user = User(user_id, email, oauth_provider, oauth_id)
    
    # Store in Redis
    if cache.is_available:
        user_data_json = json.dumps(user.to_dict())
        cache._client.set(user_key, user_data_json)
        # Also store by user_id for quick lookup
        cache._client.set(f"user:id:{user_id}", user_data_json)
    
    return user


def save_session(user_id: str, token: str):
    """Save user session in Redis"""
    cache = get_cache()
    
    if cache.is_available:
        session_key = f"session:{user_id}"
        session_data = {
            "user_id": user_id,
            "token": token,
            "created_at": datetime.utcnow().isoformat()
        }
        # Session expires when JWT expires
        cache._client.setex(
            session_key,
            JWT_EXPIRATION_HOURS * 3600,
            json.dumps(session_data)
        )


def clear_session(user_id: str):
    """Clear user session from Redis"""
    cache = get_cache()
    
    if cache.is_available:
        session_key = f"session:{user_id}"
        cache._client.delete(session_key)


async def get_microsoft_auth_url(state: str) -> str:
    """Generate Microsoft OAuth authorization URL"""
    if not MICROSOFT_CLIENT_ID:
        raise HTTPException(status_code=500, detail="Microsoft OAuth not configured")
    
    auth_url = (
        f"https://login.microsoftonline.com/{MICROSOFT_TENANT_ID}/oauth2/v2.0/authorize?"
        f"client_id={MICROSOFT_CLIENT_ID}"
        f"&response_type=code"
        f"&redirect_uri={MICROSOFT_REDIRECT_URI}"
        f"&response_mode=query"
        f"&scope=openid email profile User.Read"
        f"&state={state}"
    )
    return auth_url


async def exchange_microsoft_code(code: str) -> Dict:
    """Exchange Microsoft authorization code for access token"""
    token_url = f"https://login.microsoftonline.com/{MICROSOFT_TENANT_ID}/oauth2/v2.0/token"
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            token_url,
            data={
                "client_id": MICROSOFT_CLIENT_ID,
                "client_secret": MICROSOFT_CLIENT_SECRET,
                "code": code,
                "redirect_uri": MICROSOFT_REDIRECT_URI,
                "grant_type": "authorization_code"
            }
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to exchange Microsoft code")
        
        return response.json()


async def get_microsoft_user_info(access_token: str) -> Dict:
    """Get user info from Microsoft Graph API"""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            "https://graph.microsoft.com/v1.0/me",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to get Microsoft user info")
        
        return response.json()


async def get_google_auth_url(state: str) -> str:
    """Generate Google OAuth authorization URL"""
    if not GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=500, detail="Google OAuth not configured")
    
    auth_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?"
        f"client_id={GOOGLE_CLIENT_ID}"
        f"&response_type=code"
        f"&redirect_uri={GOOGLE_REDIRECT_URI}"
        f"&scope=openid email profile"
        f"&state={state}"
    )
    return auth_url


async def exchange_google_code(code: str) -> Dict:
    """Exchange Google authorization code for access token"""
    token_url = "https://oauth2.googleapis.com/token"
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            token_url,
            data={
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "code": code,
                "redirect_uri": GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code"
            }
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to exchange Google code")
        
        return response.json()


async def get_google_user_info(access_token: str) -> Dict:
    """Get user info from Google"""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to get Google user info")
        
        return response.json()


def get_current_user_from_cookie(request: Request) -> Optional[Dict]:
    """Extract and verify user from JWT cookie"""
    token = request.cookies.get("auth_token")
    
    if not token:
        return None
    
    payload = verify_jwt_token(token)
    return payload


def requires_auth(func):
    """Decorator to protect routes requiring authentication"""
    @wraps(func)
    async def wrapper(request: Request, *args, **kwargs):
        user_payload = get_current_user_from_cookie(request)
        
        if not user_payload:
            raise HTTPException(status_code=401, detail="Authentication required")
        
        # Attach user info to request state
        request.state.user_id = user_payload["user_id"]
        request.state.user_email = user_payload["email"]
        request.state.oauth_provider = user_payload["oauth_provider"]
        
        return await func(request, *args, **kwargs)
    
    return wrapper
