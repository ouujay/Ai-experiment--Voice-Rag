# Push to GitHub - Quick Guide

## ✅ Security Check Complete!

All sensitive data has been excluded from git:
- ✅ API Keys (Together AI)
- ✅ Database credentials
- ✅ JWT secrets and encryption keys
- ✅ User uploaded files
- ✅ Vector database
- ✅ ML models
- ✅ Personal documentation

## Next Steps

### 1. Create GitHub Repository

Go to [GitHub](https://github.com/new) and create a new repository:
- Repository name: `voicerag` (or your preferred name)
- Description: "Voice-powered document Q&A system with RAG"
- **Important**: Keep it Public or Private (your choice)
- **Do NOT** initialize with README, .gitignore, or license (we already have these)

### 2. Add GitHub Remote

```bash
# Replace YOUR_USERNAME with your GitHub username
git remote add origin https://github.com/YOUR_USERNAME/voicerag.git

# Or if you use SSH:
git remote add origin git@github.com:YOUR_USERNAME/voicerag.git
```

### 3. Push to GitHub

```bash
# Push main branch
git push -u origin master

# Or if you want to rename to 'main' (modern convention):
git branch -M main
git push -u origin main
```

### 4. Verify on GitHub

Check your repository on GitHub:
- README.md should display with project info
- SECURITY.md should explain setup process
- No `.env` files should be visible
- No sensitive API keys should be present

### 5. Add Repository URL to README

After creating the repo, update the README.md clone command:
```bash
# Edit README.md line 20 to include your actual repo URL
```

## For Team Members / Future Setup

Anyone cloning this repo will need to:

1. **Clone the repository**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/voicerag.git
   cd voicerag
   ```

2. **Copy environment files**:
   ```bash
   cp backend/.env.example backend/.env
   cp voicerag/.env.example voicerag/.env
   ```

3. **Fill in credentials** in `backend/.env`:
   - Get Together AI API key from https://api.together.xyz/
   - Set up PostgreSQL database credentials
   - Generate JWT and encryption keys (instructions in .env.example)

4. **Follow README.md** for complete setup instructions

## Troubleshooting

### If you accidentally committed sensitive data:

**STOP! Do NOT push to GitHub yet!**

1. Remove the file from git:
   ```bash
   git rm --cached <file-with-secrets>
   ```

2. Amend the commit:
   ```bash
   git commit --amend
   ```

3. Add the file to .gitignore:
   ```bash
   echo "path/to/sensitive-file" >> .gitignore
   git add .gitignore
   git commit -m "Add sensitive file to gitignore"
   ```

4. **Change all exposed credentials immediately!**

### Need to check what will be pushed?

```bash
# See what files are being tracked
git ls-tree -r master --name-only

# Search for potential secrets
git grep -i "api_key\|password\|secret" -- ':!*.md' ':!*.example'
```

## Security Reminders

- ✅ Never commit `.env` files
- ✅ Always use `.env.example` as templates
- ✅ Rotate API keys if exposed
- ✅ Review changes before pushing: `git diff origin/master`
- ✅ Keep dependencies updated
- ✅ Use branch protection rules on GitHub for production

## Repository Settings Recommendations

After pushing, configure these on GitHub:

1. **Branch Protection** (Settings → Branches):
   - Require pull request reviews
   - Require status checks to pass

2. **Secrets Management** (Settings → Secrets):
   - Add secrets for CI/CD if needed
   - Never log secrets in Actions

3. **Security** (Settings → Security):
   - Enable Dependabot alerts
   - Enable secret scanning (if available)

---

**Ready to push?** Follow steps 1-3 above!
