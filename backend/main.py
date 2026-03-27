from fastapi import FastAPI, UploadFile, File, HTTPException, Body, Form, Request
from fastapi.responses import FileResponse, Response, RedirectResponse
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
import shutil
import os
import json
import aiofiles
import aiofiles.os
import secrets
from models import Resume
from parser import parse_pdf, parse_tex
from renderer import render_pdf
from ai_engine import improve_resume_section, chat_with_resume
from cache import get_cache
from auth import (
    get_microsoft_auth_url, exchange_microsoft_code, get_microsoft_user_info,
    get_google_auth_url, exchange_google_code, get_google_user_info,
    get_or_create_user, create_jwt_token, save_session, clear_session,
    get_current_user_from_cookie, requires_auth, FRONTEND_URL, JWT_EXPIRATION_HOURS
)
from storage import get_storage
from user_config import get_user_config, update_user_llm_config

app = FastAPI(title="Adaptive-CV API")

# Directory configuration (legacy, for backward compatibility)
RESUME_DIR = "resumes"
LOGO_DIR = "logos"

# Ensure directories exist on startup
os.makedirs(RESUME_DIR, exist_ok=True)
os.makedirs(LOGO_DIR, exist_ok=True)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Welcome to Adaptive-CV API"}

# ============================================
# AUTHENTICATION ENDPOINTS
# ============================================

@app.get("/auth/login/microsoft")
async def login_microsoft():
    """Initiate Microsoft OAuth flow"""
    state = secrets.token_urlsafe(32)
    auth_url = await get_microsoft_auth_url(state)
    # Store state in session for verification (implement state validation if needed)
    return {"auth_url": auth_url}


@app.get("/auth/callback/microsoft")
async def callback_microsoft(code: str, state: str, response: Response):
    """Handle Microsoft OAuth callback"""
    try:
        # Exchange code for token
        token_data = await exchange_microsoft_code(code)
        access_token = token_data["access_token"]
        
        # Get user info
        user_info = await get_microsoft_user_info(access_token)
        email = user_info.get("mail") or user_info.get("userPrincipalName")
        oauth_id = user_info["id"]
        
        # Get or create user
        user = get_or_create_user(email, "microsoft", oauth_id)
        
        # Create JWT token
        jwt_token = create_jwt_token(user)
        
        # Save session
        save_session(user.user_id, jwt_token)
        
        # Set httpOnly cookie
        response.set_cookie(
            key="auth_token",
            value=jwt_token,
            httponly=True,
            secure=False,  # Set to True in production with HTTPS
            samesite="lax",
            max_age=JWT_EXPIRATION_HOURS * 3600
        )
        
        # Redirect to frontend
        return RedirectResponse(url=f"{FRONTEND_URL}?auth=success")
    
    except Exception as e:
        print(f"Microsoft OAuth error: {e}")
        return RedirectResponse(url=f"{FRONTEND_URL}?auth=error&message={str(e)}")


@app.get("/auth/login/google")
async def login_google():
    """Initiate Google OAuth flow"""
    state = secrets.token_urlsafe(32)
    auth_url = await get_google_auth_url(state)
    return {"auth_url": auth_url}


@app.get("/auth/callback/google")
async def callback_google(code: str, state: str, response: Response):
    """Handle Google OAuth callback"""
    try:
        # Exchange code for token
        token_data = await exchange_google_code(code)
        access_token = token_data["access_token"]
        
        # Get user info
        user_info = await get_google_user_info(access_token)
        email = user_info["email"]
        oauth_id = user_info["id"]
        
        # Get or create user
        user = get_or_create_user(email, "google", oauth_id)
        
        # Create JWT token
        jwt_token = create_jwt_token(user)
        
        # Save session
        save_session(user.user_id, jwt_token)
        
        # Set httpOnly cookie
        response.set_cookie(
            key="auth_token",
            value=jwt_token,
            httponly=True,
            secure=False,  # Set to True in production with HTTPS
            samesite="lax",
            max_age=JWT_EXPIRATION_HOURS * 3600
        )
        
        # Redirect to frontend
        return RedirectResponse(url=f"{FRONTEND_URL}?auth=success")
    
    except Exception as e:
        print(f"Google OAuth error: {e}")
        return RedirectResponse(url=f"{FRONTEND_URL}?auth=error&message={str(e)}")


@app.post("/auth/logout")
async def logout(request: Request, response: Response):
    """Logout user and clear session"""
    user_payload = get_current_user_from_cookie(request)
    
    if user_payload:
        clear_session(user_payload["user_id"])
    
    # Clear cookie
    response.delete_cookie(key="auth_token")
    
    return {"message": "Logged out successfully"}


@app.get("/auth/me")
async def get_current_user(request: Request):
    """Get current authenticated user info"""
    user_payload = get_current_user_from_cookie(request)
    
    if not user_payload:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    return {
        "user_id": user_payload["user_id"],
        "email": user_payload["email"],
        "oauth_provider": user_payload["oauth_provider"]
    }


# ============================================
# USER CONFIGURATION ENDPOINTS
# ============================================

class UpdateConfigRequest(BaseModel):
    api_key: Optional[str] = None
    provider: Optional[str] = None
    model_name: Optional[str] = None


@app.get("/config")
@requires_auth
async def get_config(request: Request):
    """Get user's LLM configuration (without exposing full API key)"""
    user_id = request.state.user_id
    config = get_user_config(user_id)
    
    # Return config without exposing full API key
    return {
        "has_api_key": bool(config.llm_api_key),
        "llm_provider": config.llm_provider,
        "llm_model": config.llm_model,
        "preferences": config.preferences
    }


@app.post("/config")
@requires_auth
async def update_config(request: Request, config_update: UpdateConfigRequest):
    """Update user's LLM configuration"""
    user_id = request.state.user_id
    
    updated_config = update_user_llm_config(
        user_id=user_id,
        api_key=config_update.api_key,
        provider=config_update.provider,
        model=config_update.model_name
    )
    
    return {
        "message": "Configuration updated",
        "has_api_key": bool(updated_config.llm_api_key),
        "llm_provider": updated_config.llm_provider,
        "llm_model": updated_config.llm_model
    }


# ============================================
# RESUME ENDPOINTS (NOW PROTECTED)
# ============================================

@app.get("/cache/stats")
@requires_auth
async def cache_stats(request: Request):
    """Get Redis cache statistics"""
    return get_cache().get_stats()

@app.post("/cache/clear")
@requires_auth
async def clear_cache(request: Request):
    """Clear user's cache entries"""
    user_id = request.state.user_id
    cache = get_cache()
    if cache.is_available:
        # Clear only this user's cache keys
        keys = cache._client.keys(f"adaptive_cv:user:{user_id}:*")
        if keys:
            cache._client.delete(*keys)
            return {"message": f"Cleared {len(keys)} cache entries"}
    return {"message": "Cache cleared"}

@app.post("/parse")
@requires_auth
async def parse_resume(
    request: Request,
    file: UploadFile = File(...)
):
    """Parse uploaded resume using user's stored API key"""
    user_id = request.state.user_id
    
    # Get user's LLM config
    config = get_user_config(user_id)
    
    if not config.llm_api_key:
        raise HTTPException(status_code=400, detail="Please configure your API key in settings first")
    
    print(f"DEBUG: Parsing for user {user_id}. Provider: {config.llm_provider}, Model: {config.llm_model}", flush=True)
    content = await file.read()
    filename = file.filename.lower()
    
    # Check cache first (with user isolation)
    cache = get_cache()
    cached_data = cache.get_parsed_resume(content, config.llm_provider, config.llm_model, user_id)
    if cached_data:
        return Resume(**cached_data)
    
    try:
        if filename.endswith(".pdf"):
            resume = await parse_pdf(content, config.llm_api_key, config.llm_provider, config.llm_model)
        elif filename.endswith(".tex"):
            resume = await parse_tex(content, config.llm_api_key, config.llm_provider, config.llm_model)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type. Please upload PDF or LaTeX.")
        
        # Cache the parsed result (with user isolation)
        cache.set_parsed_resume(content, config.llm_provider, config.llm_model, resume.model_dump(), user_id)
        
        # Save to S3 instead of local filesystem
        storage = get_storage()
        try:
            # Save original file to S3
            storage.upload_file(
                user_id=user_id,
                file_type="resumes",
                filename=filename,
                content=content,
                encrypt=False  # Resume files don't need encryption
            )
            
            # Save parsed JSON to S3
            json_filename = filename.rsplit(".", 1)[0] + ".json"
            json_content = resume.model_dump_json(indent=2).encode('utf-8')
            storage.upload_file(
                user_id=user_id,
                file_type="resumes",
                filename=json_filename,
                content=json_content,
                encrypt=False
            )
        except Exception as save_error:
            print(f"Warning: Could not save to S3: {save_error}")
            
        return resume
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/generate")
@requires_auth
async def generate_resume(request: Request, resume: Resume):
    """Generate PDF from resume data using user's cached S3 storage"""
    user_id = request.state.user_id
    
    try:
        # Check PDF cache (with user isolation)
        cache = get_cache()
        resume_json = resume.model_dump_json()
        cached_pdf = cache.get_generated_pdf(resume_json, user_id)
        
        if cached_pdf:
            return Response(
                content=cached_pdf,
                media_type="application/pdf",
                headers={"Content-Disposition": "attachment; filename=resume.pdf"}
            )
        
        # Generate PDF
        output_file = render_pdf(resume, "generated_resume.pdf")
        
        # Read the PDF
        async with aiofiles.open(output_file, "rb") as f:
            pdf_content = await f.read()
        
        # Cache the PDF (with user isolation)
        cache.set_generated_pdf(resume_json, pdf_content, user_id)
        
        return Response(
            content=pdf_content,
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=resume.pdf"}
        )
    except Exception as e:
        print(f"PDF generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/improve")
@requires_auth
async def improve_section(
    request: Request,
    content: str = Body(...),
    job_description: str = Body(...)
):
    """Improve resume section using user's stored API key"""
    user_id = request.state.user_id
    
    # Get user's LLM config
    config = get_user_config(user_id)
    
    if not config.llm_api_key:
        raise HTTPException(status_code=400, detail="Please configure your API key in settings")
    
    try:
        improved = await improve_resume_section(
            content, job_description, 
            config.llm_api_key, config.llm_provider, config.llm_model
        )
        return {"improved_content": improved}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
class ChatRequest(BaseModel):
    current_resume: dict
    chat_history: list
    user_message: str

@app.post("/chat")
@requires_auth
async def chat_endpoint(request: Request, chat_req: ChatRequest):
    """Chat with AI using user's stored API key"""
    user_id = request.state.user_id
    
    # Get user's LLM config
    config = get_user_config(user_id)
    
    if not config.llm_api_key:
        raise HTTPException(status_code=400, detail="Please configure your API key in settings")
    
    try:
        response_message = await chat_with_resume(
            chat_req.current_resume,
            chat_req.chat_history,
            chat_req.user_message,
            config.llm_api_key,
            config.llm_provider,
            config.llm_model
        )
        return {"message": response_message}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Resume Management Endpoints

@app.post("/upload-logo")
@requires_auth
async def upload_logo(request: Request, file: UploadFile = File(...)):
    """Upload a company/organization logo for the resume to user's S3 storage"""
    user_id = request.state.user_id
    
    try:
        # Validate file type
        if not file.content_type in ["image/png", "image/jpeg", "image/jpg"]:
            raise HTTPException(status_code=400, detail="Only PNG and JPEG images are supported")
        
        # Generate safe filename
        file_extension = file.filename.split(".")[-1]
        safe_filename = f"logo_{os.urandom(8).hex()}.{file_extension}"
        
        # Read file content
        content = await file.read()
        
        # Upload to S3
        storage = get_storage()
        storage.upload_file(
            user_id=user_id,
            file_type="logos",
            filename=safe_filename,
            content=content,
            encrypt=False
        )
        
        # Return S3-style path for consistency
        logo_path = f"users/{user_id}/logos/{safe_filename}"
        
        return {"logo_path": logo_path, "filename": safe_filename}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class SaveRequest(BaseModel):
    filename: str
    resume_data: dict

@app.post("/save-version")
@requires_auth
async def save_version(request: Request, save_req: SaveRequest):
    """Save resume version to user's S3 storage"""
    user_id = request.state.user_id
    storage = get_storage()
    
    try:
        # Sanitize filename
        base_name = save_req.filename.replace(" ", "_").replace("/", "_").replace("\\", "_")
        base_name = "".join(c for c in base_name if c.isalnum() or c in "._-")
        
        if not base_name:
            base_name = "untitled"
        
        if not base_name.endswith(".json"):
            json_filename = f"{base_name}.json"
        else:
            json_filename = base_name
        
        # Save JSON to S3
        json_content = json.dumps(save_req.resume_data, indent=2).encode('utf-8')
        storage.upload_file(
            user_id=user_id,
            file_type="resumes",
            filename=json_filename,
            content=json_content,
            encrypt=False
        )
        
        # Generate and save PDF to S3
        pdf_filename = json_filename.replace(".json", ".pdf")
        
        try:
            resume_obj = Resume(**save_req.resume_data)
            output_file = render_pdf(resume_obj, "temp_resume.pdf")
            
            # Read generated PDF
            async with aiofiles.open(output_file, "rb") as f:
                pdf_content = await f.read()
            
            # Upload PDF to S3
            storage.upload_file(
                user_id=user_id,
                file_type="resumes",
                filename=pdf_filename,
                content=pdf_content,
                encrypt=False
            )
            
            # Cleanup temp file
            if os.path.exists(output_file):
                os.remove(output_file)
            if os.path.exists("temp_resume.tex"):
                os.remove("temp_resume.tex")
            
            return {"message": "Saved successfully", "files": [json_filename, pdf_filename]}
        
        except Exception as pdf_error:
            print(f"PDF generation failed: {pdf_error}")
            return {
                "message": "JSON saved, PDF generation failed", 
                "files": [json_filename],
                "warning": str(pdf_error)
            }
    
    except Exception as e:
        print(f"Save error: {e}")
        raise HTTPException(status_code=500, detail=f"Save failed: {str(e)}")

@app.get("/resumes")
@requires_auth
async def list_resumes(request: Request):
    """List user's resumes from S3 storage"""
    user_id = request.state.user_id
    storage = get_storage()
    
    try:
        files = storage.list_user_files(user_id, "resumes")
        return {"files": sorted(files)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/resumes/{filename}")
@requires_auth
async def get_resume(request: Request, filename: str):
    """Get specific resume file from user's S3 storage"""
    user_id = request.state.user_id
    storage = get_storage()
    
    # Sanitize filename to prevent path traversal
    safe_filename = os.path.basename(filename)
    
    try:
        content = storage.download_file(user_id, "resumes", safe_filename, decrypt=False)
        
        if not content:
            raise HTTPException(status_code=404, detail="File not found")
        
        if filename.endswith(".json"):
            return json.loads(content.decode('utf-8'))
        else:
            # Return PDF file
            return Response(
                content=content,
                media_type="application/pdf",
                headers={"Content-Disposition": f"attachment; filename={safe_filename}"}
            )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/resumes/{filename}")
@requires_auth
async def delete_resume(request: Request, filename: str):
    """Delete resume from user's S3 storage"""
    user_id = request.state.user_id
    storage = get_storage()
    
    try:
        # Sanitize filename
        safe_filename = os.path.basename(filename)
        
        # Delete the file
        storage.delete_file(user_id, "resumes", safe_filename)
        
        # Also try to delete associated PDF/JSON
        if filename.endswith(".json"):
            pdf_filename = safe_filename.replace(".json", ".pdf")
            try:
                storage.delete_file(user_id, "resumes", pdf_filename)
            except:
                pass
        elif filename.endswith(".pdf"):
            json_filename = safe_filename.replace(".pdf", ".json")
            try:
                storage.delete_file(user_id, "resumes", json_filename)
            except:
                pass
        
        return {"message": "Deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class RenameRequest(BaseModel):
    new_filename: str

@app.put("/resumes/{filename}")
@requires_auth
async def rename_resume(request: Request, filename: str, rename_req: RenameRequest):
    """Rename resume in user's S3 storage"""
    user_id = request.state.user_id
    storage = get_storage()
    
    try:
        old_filename = os.path.basename(filename)
        new_name = rename_req.new_filename
        
        # Ensure extensions match
        if filename.endswith(".json") and not new_name.endswith(".json"):
            new_name += ".json"
        elif filename.endswith(".pdf") and not new_name.endswith(".pdf"):
            new_name += ".pdf"
        
        # Download old file
        content = storage.download_file(user_id, "resumes", old_filename, decrypt=False)
        if not content:
            raise HTTPException(status_code=404, detail="File not found")
        
        # Upload with new name
        storage.upload_file(user_id, "resumes", new_name, content, encrypt=False)
        
        # Delete old file
        storage.delete_file(user_id, "resumes", old_filename)
        
        # Rename associated file if exists
        if filename.endswith(".json"):
            old_pdf = old_filename.replace(".json", ".pdf")
            new_pdf = new_name.replace(".json", ".pdf")
            pdf_content = storage.download_file(user_id, "resumes", old_pdf, decrypt=False)
            if pdf_content:
                storage.upload_file(user_id, "resumes", new_pdf, pdf_content, encrypt=False)
                storage.delete_file(user_id, "resumes", old_pdf)
        
        return {"message": "Renamed successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
