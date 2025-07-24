# Railway Deployment Guide for HandMeHomes

## Fixed Issues

### 1. PostgreSQL psycopg2-binary Build Issue
- **Problem**: `psycopg2-binary==2.9.5` was failing to build from source
- **Solution**: 
  - Updated to `psycopg2-binary==2.9.9` (compatible with Python 3.12)
  - Added PostgreSQL development packages to nixpacks.toml
  - Created simplified `requirements_railway.txt`

### 2. Python Version Compatibility
- **Problem**: Dockerfile was using Python 3.9
- **Solution**: Updated to Python 3.12 for better compatibility

### 3. Build System Configuration
- **Problem**: Railway was using Nixpacks but missing PostgreSQL dependencies
- **Solution**: 
  - Updated `railway.json` to use Dockerfile builder
  - Enhanced `nixpacks.toml` with proper PostgreSQL packages
  - Created `.dockerignore` for optimized builds

## Deployment Steps

### 1. Environment Variables (Set in Railway Dashboard)
```
# Database and Redis (Railway will provide these)
DATABASE_URL=postgresql://postgres:password@host:port/database
REDIS_URL=redis://default:password@redis.railway.internal:6379

# Stripe Configuration (Replace with your actual keys)
STRIPE_SECRET_KEY=sk_live_your_secret_key_here
STRIPE_PUBLISHABLE_KEY=pk_live_your_publishable_key_here
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret_here

# Flask Configuration
SECRET_KEY=your-secret-key-for-sessions
FLASK_ENV=production
FLASK_DEBUG=False
```

### 2. Build Configuration
- **Builder**: Dockerfile (recommended) or Nixpacks
- **Requirements**: `requirements_railway.txt` (simplified)
- **Python Version**: 3.12

### 3. Start Command
```bash
python app.py
```

## Troubleshooting

### If psycopg2-binary still fails:
1. Check that PostgreSQL development packages are installed
2. Verify Python version compatibility
3. Try using the Dockerfile builder instead of Nixpacks

### If environment variables are not loading:
1. The app has fallback hardcoded values for Railway
2. Check Railway dashboard for variable injection
3. Verify variable names match exactly

### If build times out:
1. Use `.dockerignore` to reduce build context
2. Consider using `requirements_railway.txt` instead of full requirements
3. Check for large files in the repository

## Monitoring

- Health check endpoint: `/health`
- Debug endpoint: `/debug`
- System status: `/api/system/health`

## Notes

- The app includes fallback configuration for Railway deployment
- Stripe integration is pre-configured with live keys
- Database connection is forced to Railway PostgreSQL
- Redis connection is configured for Railway Redis service 