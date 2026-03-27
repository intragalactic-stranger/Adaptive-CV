# 🔐 OAuth & AWS Setup Guide for Adaptive-CV

This guide walks you through setting up Microsoft SSO, Google SSO, and AWS S3 storage for Adaptive-CV.

---

## 📋 Prerequisites

- **Microsoft Account** (Outlook, Office 365, or Azure AD)
- **Google Account** (for Google Cloud Console)
- **AWS Account** (for S3 storage)
- Admin access to configure OAuth apps

---

## 🔵 Microsoft Azure AD OAuth Setup

### Step 1: Register Application

1. Go to [Azure Portal - App Registrations](https://portal.azure.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade)
2. Click **"New registration"**
3. Fill in the form:
   - **Name**: `Adaptive-CV` (or your preferred name)
   - **Supported account types**: Select **"Accounts in any organizational directory and personal Microsoft accounts"**
   - **Redirect URI**: 
     - Type: **Web**
     - URL: `http://localhost:8000/auth/callback/microsoft` (dev)
     - For production: `https://your-domain.com/auth/callback/microsoft`
4. Click **"Register"**

### Step 2: Get Client ID and Secret

1. After registration, you'll see the **Overview** page
2. Copy the **Application (client) ID** → This is your `MICROSOFT_CLIENT_ID`
3. Copy the **Directory (tenant) ID** → This is your `MICROSOFT_TENANT_ID` (or use `common` for multi-tenant)
4. Go to **"Certificates & secrets"** in the left menu
5. Click **"New client secret"**
6. Add a description (e.g., "Adaptive-CV Backend")
7. Select expiration (recommend 24 months)
8. Click **"Add"**
9. **Copy the secret VALUE immediately** → This is your `MICROSOFT_CLIENT_SECRET`
   - ⚠️ You won't be able to see this again!

### Step 3: Configure API Permissions

1. Go to **"API permissions"** in the left menu
2. Click **"Add a permission"**
3. Select **"Microsoft Graph"**
4. Select **"Delegated permissions"**
5. Add these permissions:
   - `User.Read` (basic profile info)
   - `email` (email address)
   - `openid` (authentication)
   - `profile` (basic profile)
6. Click **"Add permissions"**
7. Click **"Grant admin consent"** (if you're an admin) or ask your admin to approve

### Step 4: Add to .env

```bash
MICROSOFT_CLIENT_ID=your_application_client_id_here
MICROSOFT_CLIENT_SECRET=your_client_secret_value_here
MICROSOFT_TENANT_ID=common
MICROSOFT_REDIRECT_URI=http://localhost:8000/auth/callback/microsoft
```

---

## 🔴 Google Cloud OAuth Setup

### Step 1: Create/Select Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing:
   - Click the project dropdown at the top
   - Click **"New Project"**
   - Name: `Adaptive-CV`
   - Click **"Create"**

### Step 2: Configure OAuth Consent Screen

1. Go to **"APIs & Services"** → **"OAuth consent screen"**
2. Select user type:
   - **External** (for public use)
   - **Internal** (if using Google Workspace and only for your organization)
3. Fill in the form:
   - **App name**: `Adaptive-CV`
   - **User support email**: Your email
   - **Developer contact**: Your email
4. Click **"Save and Continue"**
5. Add scopes:
   - `openid`
   - `email`
   - `profile`
6. Click **"Save and Continue"**
7. Add test users (if in testing mode):
   - Add your email and any other testers
8. Click **"Save and Continue"**

### Step 3: Create OAuth Credentials

1. Go to **"APIs & Services"** → **"Credentials"**
2. Click **"Create Credentials"** → **"OAuth client ID"**
3. Fill in the form:
   - **Application type**: **Web application**
   - **Name**: `Adaptive-CV Backend`
   - **Authorized redirect URIs**:
     - Click **"Add URI"**
     - Enter: `http://localhost:8000/auth/callback/google` (dev)
     - For production: `https://your-domain.com/auth/callback/google`
4. Click **"Create"**
5. A dialog will show your credentials:
   - Copy **Client ID** → This is your `GOOGLE_CLIENT_ID`
   - Copy **Client secret** → This is your `GOOGLE_CLIENT_SECRET`

### Step 4: Add to .env

```bash
GOOGLE_CLIENT_ID=your_client_id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your_client_secret_here
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/callback/google
```

---

## ☁️ AWS S3 Setup

### Step 1: Create S3 Bucket

1. Go to [AWS S3 Console](https://s3.console.aws.amazon.com/s3/)
2. Click **"Create bucket"**
3. Configure:
   - **Bucket name**: `adaptive-cv-user-data` (must be globally unique)
   - **Region**: Select your preferred region (e.g., `us-east-1`)
   - **Block Public Access**: Keep all boxes **checked** (we want private bucket)
   - **Bucket Versioning**: Enable (recommended for data safety)
   - **Server-side encryption**: Enable (AES-256 or AWS-KMS)
4. Click **"Create bucket"**

### Step 2: Configure CORS (Optional)

If you want to support direct browser uploads (not currently implemented):

1. Select your bucket → **"Permissions"** tab
2. Scroll to **"Cross-origin resource sharing (CORS)"**
3. Click **"Edit"** and add:

```json
[
    {
        "AllowedHeaders": ["*"],
        "AllowedMethods": ["GET", "PUT", "POST", "DELETE"],
        "AllowedOrigins": ["http://localhost:5173"],
        "ExposeHeaders": []
    }
]
```

### Step 3: Create IAM User

1. Go to [AWS IAM Console](https://console.aws.amazon.com/iam/)
2. Click **"Users"** → **"Create user"**
3. **User name**: `adaptive-cv-backend`
4. Click **"Next"**
5. **Permissions**: Click **"Attach policies directly"**
6. Search and select **"AmazonS3FullAccess"** (or create custom policy for specific bucket)
7. Click **"Next"** → **"Create user"**

### Step 4: Generate Access Keys

1. Click on the newly created user
2. Go to **"Security credentials"** tab
3. Scroll to **"Access keys"**
4. Click **"Create access key"**
5. Select **"Application running outside AWS"**
6. Click **"Next"** → **"Create access key"**
7. **Copy both keys**:
   - **Access key ID** → `AWS_ACCESS_KEY_ID`
   - **Secret access key** → `AWS_SECRET_ACCESS_KEY`
   - ⚠️ Download the CSV or save these somewhere safe!

### Step 5: Add to .env

```bash
AWS_ACCESS_KEY_ID=AKIA...your_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here
AWS_S3_BUCKET_NAME=adaptive-cv-user-data
AWS_REGION=us-east-1
```

---

## 🔑 Generate Security Keys

Generate strong random keys for JWT and encryption:

```bash
# Generate JWT secret
python3 -c "import secrets; print('JWT_SECRET_KEY=' + secrets.token_urlsafe(32))"

# Generate encryption master key
python3 -c "import secrets; print('ENCRYPTION_MASTER_KEY=' + secrets.token_urlsafe(32))"
```

Add these to your `.env` file.

---

## ✅ Verify Configuration

1. Create `.env` file in `backend/` directory:

```bash
cd backend
cp .env.example .env
```

2. Fill in all the credentials you collected above

3. Test the configuration:

```bash
python3 -c "from storage import get_storage; print('S3:', get_storage().available)"
python3 -c "from cache import get_cache; print('Redis:', get_cache().is_available)"
```

---

## 🚀 Start the Application

```bash
# From project root
./run.sh
```

Or manually:

```bash
# Terminal 1: Backend
cd backend
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Terminal 2: Frontend  
cd frontend
pnpm install
pnpm dev
```

---

## 🧪 Test OAuth Flow

1. Open http://localhost:5173
2. Click **"Continue with Microsoft"** or **"Continue with Google"**
3. Complete the OAuth flow
4. You should be redirected back to the app, logged in
5. Check that your email appears in the sidebar
6. Go to Settings (gear icon) and configure your LLM API key
7. Upload a resume to test

---

## 🔄 Migrate Existing Data

If you have existing resumes/logos in local directories:

```bash
cd backend

# Preview what will be migrated (dry run)
python migrate_to_s3.py --dry-run

# Perform actual migration
python migrate_to_s3.py

# Remove local files after verification
rm -rf resumes/* logos/*
```

---

## 🌐 Production Deployment

### Update OAuth Redirect URIs

1. **Microsoft Azure**:
   - Go to your app → **"Authentication"**
   - Add production redirect URI: `https://your-domain.com/auth/callback/microsoft`

2. **Google Cloud Console**:
   - Go to your OAuth client → **"Authorized redirect URIs"**
   - Add production redirect URI: `https://your-domain.com/auth/callback/google`

### Update .env for Production

```bash
FRONTEND_URL=https://your-domain.com
BACKEND_URL=https://api.your-domain.com

MICROSOFT_REDIRECT_URI=https://api.your-domain.com/auth/callback/microsoft
GOOGLE_REDIRECT_URI=https://api.your-domain.com/auth/callback/google

# Enable secure cookies
SECURE_COOKIES=true
```

---

## 🆘 Troubleshooting

### "S3 credentials not configured"
- Check that `.env` file exists in `backend/` directory
- Verify `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, and `AWS_S3_BUCKET_NAME` are set
- Test: `aws s3 ls` (if AWS CLI installed)

### "Microsoft OAuth not configured"
- Check that `MICROSOFT_CLIENT_ID` and `MICROSOFT_CLIENT_SECRET` are in `.env`
- Verify redirect URI matches exactly in Azure portal

### "Google OAuth not configured"
- Check that `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` are in `.env`
- Verify redirect URI matches exactly in Google Cloud Console

### "401 Unauthorized" errors
- Clear browser cookies and try logging in again
- Check that JWT_SECRET_KEY is set in `.env`
- Verify backend logs for token validation errors

---

## 📞 Support

For issues, contact: ganeshanarumuganainar@gmail.com
