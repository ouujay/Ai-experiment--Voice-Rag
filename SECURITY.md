# Security Guidelines

## Sensitive Files Excluded from Git

The following files contain sensitive information and are **automatically excluded** via `.gitignore`:

### API Keys & Secrets
- ✅ `backend/.env` - Contains:
  - `TOGETHER_API_KEY` - Together AI API key
  - `DATABASE_URL` - PostgreSQL credentials
  - `JWT_SECRET_KEY` - JWT signing key
  - `ENCRYPTION_KEY` - Database encryption key
- ✅ `voicerag/.env` - Frontend environment config

### User Data
- ✅ `backend/uploads/` - User uploaded documents
- ✅ `backend/chroma_db/` - Vector database (contains document embeddings)

### Generated Models
- ✅ `backend/models/` - Trained TF-IDF and Word2Vec models
- ✅ `backend/vosk-model/` - Vosk speech recognition model (39MB)

### Development Files
- ✅ `.claude/` - Claude Code settings
- ✅ `CLAUDE.md` - Personal project notes
- ✅ `SYSTEM_STATUS.md` - Development status
- ✅ `venv/` - Python virtual environment
- ✅ `node_modules/` - Node.js dependencies

## Setup for New Users

### 1. Environment Variables
Copy the example files and fill in your credentials:

```bash
# Backend
cp backend/.env.example backend/.env
# Edit backend/.env with your API keys

# Frontend
cp voicerag/.env.example voicerag/.env
# Edit if needed (default should work)
```

### 2. Generate Secure Keys

**JWT Secret Key:**
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

**Encryption Key:**
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 3. Database Setup
```bash
# Create PostgreSQL database
createdb voicerag

# Update DATABASE_URL in backend/.env
DATABASE_URL=postgresql://username:password@localhost:5432/voicerag
```

### 4. Together AI API Key
1. Sign up at https://api.together.xyz/
2. Generate an API key
3. Add to `backend/.env`: `TOGETHER_API_KEY=your_key_here`

## Security Best Practices

### For Development
- ✅ Never commit `.env` files
- ✅ Use strong, unique passwords for database
- ✅ Rotate API keys regularly
- ✅ Keep dependencies updated
- ✅ Review `.gitignore` before committing

### For Production
- 🔒 Use environment variables (not `.env` files)
- 🔒 Enable HTTPS/TLS
- 🔒 Configure CORS for your domain only
- 🔒 Use strong JWT secrets (64+ characters)
- 🔒 Enable database connection pooling
- 🔒 Set up rate limiting
- 🔒 Use a secrets manager (AWS Secrets Manager, HashiCorp Vault, etc.)
- 🔒 Enable audit logging
- 🔒 Regular security updates

## Verifying Security

Before pushing to GitHub, run:

```bash
# Check what files will be committed
git add -n .

# Check ignored files
git status --ignored

# Verify no sensitive data
git diff --cached | grep -i "api_key\|secret\|password"
```

If you accidentally committed sensitive data:
1. **DO NOT** push to GitHub
2. Remove the file from git history:
   ```bash
   git rm --cached <file>
   git commit --amend
   ```
3. Change all exposed credentials immediately

## Reporting Security Issues

If you discover a security vulnerability:
1. **DO NOT** open a public issue
2. Email the maintainer directly
3. Provide details of the vulnerability
4. Allow time for a fix before public disclosure

## License

This security policy is part of the VoiceRAG project.
