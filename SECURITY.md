# Security Guide

## Environment Variables

This project uses environment variables to manage sensitive configuration. All secrets are stored in `.env` files that are excluded from version control.

### Files Overview

| File | Purpose | Version Control |
|------|---------|----------------|
| `.env` | Local development secrets | **IGNORED** (not committed) |
| `.env.example` | Template with placeholder values | **COMMITTED** (safe to share) |
| `.env.docker` | Docker deployment secrets | **IGNORED** (not committed) |
| `.env.docker.example` | Docker template with placeholders | **COMMITTED** (safe to share) |

### Setup Instructions

1. **For local development:**
   ```bash
   cp .env.example .env
   ```
   Then edit `.env` and add your real credentials.

2. **For Docker deployment:**
   ```bash
   cp .env.docker.example .env.docker
   ```
   Then edit `.env.docker` and add your production credentials.

### Required Secrets

#### Telegram Bot Token
- Get from [@BotFather](https://t.me/BotFather)
- Format: `TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`
- **NEVER commit this to git**

#### Database Credentials
- Format: `DATABASE_URL=postgresql://username:password@host:port/database`
- Use strong passwords (16+ characters)
- Different credentials for dev/prod

#### Admin IDs
- Your Telegram user ID
- Format: `TELEGRAM_ADMIN_IDS=[123456789]`
- Get your ID from [@userinfobot](https://t.me/userinfobot)

### Security Checklist

- [ ] `.env` files are in `.gitignore`
- [ ] No secrets in `.env.example` files
- [ ] Strong database passwords set
- [ ] `DEBUG=false` in production
- [ ] Telegram bot token is valid and secret
- [ ] Admin IDs are correct

### What's Protected

The `.gitignore` file prevents these files from being committed:
- `.env`
- `.env.local`
- `.env.*.local`
- `.env.docker`

### If You Accidentally Commit Secrets

1. **Immediately revoke/regenerate** the exposed credentials:
   - Telegram: Use @BotFather to regenerate token
   - Database: Change passwords

2. **Remove from git history:**
   ```bash
   git filter-branch --force --index-filter \
     "git rm --cached --ignore-unmatch .env" \
     --prune-empty --tag-name-filter cat -- --all
   ```

3. **Force push** (⚠️ WARNING: This rewrites history):
   ```bash
   git push origin --force --all
   ```

### Best Practices

1. **Never hardcode secrets** in Python files
2. **Use different credentials** for dev/staging/prod
3. **Rotate secrets regularly** (every 90 days)
4. **Use environment-specific** `.env` files
5. **Review commits** before pushing to ensure no secrets leak

### Current Configuration

All sensitive data is properly loaded from environment variables via `app/core/config.py:1` using `pydantic-settings`.

No hardcoded secrets were found in the codebase ✓
