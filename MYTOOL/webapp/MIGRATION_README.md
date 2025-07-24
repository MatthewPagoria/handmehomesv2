# 🚀 HandMeHomes Production Migration Guide

**Moving from JSON files to PostgreSQL + Redis for production deployment**

## 📋 **Prerequisites**

✅ **Completed:** Stripe integration  
✅ **Completed:** Infrastructure setup  
✅ **Completed:** Tier gating system  
✅ **Next:** Database migration + production deployment

---

## 🗄️ **Step 1: Create DigitalOcean Services**

### **A. PostgreSQL Database**
1. Go to [DigitalOcean Databases](https://cloud.digitalocean.com/databases)
2. Click **"Create Database"**
3. **Settings:**
   - **Database Engine:** PostgreSQL 14
   - **Plan:** Basic ($15/month)
   - **Configuration:** 1GB RAM, 1 vCPU, 25GB SSD
   - **Region:** Choose closest to your users (e.g., `nyc3` for US East)
   - **Database Name:** `homeharvest`
   - **Tags:** `production`, `handmehomes`

4. **Wait for creation** (3-5 minutes)
5. **Copy connection details:**
   ```
   Host: your-db-host.db.ondigitalocean.com
   Port: 25060
   Database: homeharvest
   Username: doadmin
   Password: your-db-password
   ```

### **B. Redis Cache**
1. Go to [DigitalOcean Databases](https://cloud.digitalocean.com/databases)
2. Click **"Create Database"**
3. **Settings:**
   - **Database Engine:** Redis 7
   - **Plan:** Basic ($15/month)
   - **Configuration:** 1GB RAM
   - **Region:** Same as PostgreSQL
   - **Tags:** `production`, `handmehomes`

4. **Wait for creation** (2-3 minutes)
5. **Copy connection details:**
   ```
   Host: your-redis-host.redis.ondigitalocean.com
   Port: 25061
   Password: your-redis-password
   ```

### **C. Spaces (Optional)**
1. Go to [DigitalOcean Spaces](https://cloud.digitalocean.com/spaces)
2. Click **"Create Space"**
3. **Settings:**
   - **Name:** `handmehomes-storage`
   - **Region:** Same as your databases
   - **Enable CDN:** Yes

---

## 🔧 **Step 2: Set Up Environment Variables**

Create a `.env.production` file in your project root:

```bash
# Database Configuration
DATABASE_URL=postgresql://doadmin:your-db-password@your-db-host.db.ondigitalocean.com:25060/homeharvest?sslmode=require

# Redis Configuration
REDIS_URL=redis://:your-redis-password@your-redis-host.redis.ondigitalocean.com:25061

# Flask Configuration
FLASK_ENV=production
SECRET_KEY=your-super-secret-key-here-32-characters-long

# Stripe Configuration (already set)
STRIPE_SECRET_KEY=sk_live_your_stripe_secret_key
STRIPE_PUBLISHABLE_KEY=pk_live_your_stripe_publishable_key
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret

# API Keys
OPENAI_API_KEY=your-openai-api-key

# Optional: Email configuration
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password

# Optional: Spaces configuration
SPACES_KEY=your-spaces-key
SPACES_SECRET=your-spaces-secret
SPACES_BUCKET=handmehomes-storage
SPACES_REGION=nyc3
```

---

## 🏃‍♂️ **Step 3: Install Migration Dependencies**

```bash
# Install PostgreSQL dependencies
pip install psycopg2-binary

# Install Redis dependencies
pip install redis

# Install additional production dependencies
pip install gunicorn python-dotenv
```

---

## 🔄 **Step 4: Run the Migration**

### **A. Test Database Connection**
```bash
# Test PostgreSQL connection
python -c "
import psycopg2
conn = psycopg2.connect('your-database-url-here')
cursor = conn.cursor()
cursor.execute('SELECT version();')
print('PostgreSQL connected:', cursor.fetchone())
conn.close()
"
```

### **B. Run Migration Script**
```bash
cd MYTOOL/webapp

# Load production environment
export $(cat .env.production | xargs)

# Run migration
python migrate_to_postgres.py --db-url "$DATABASE_URL"
```

### **C. Verify Migration**
```bash
# Verify the migration
python migrate_to_postgres.py --db-url "$DATABASE_URL" --verify-only
```

**Expected output:**
```
✅ Migration completed successfully!
Total users in database: X
Total subscriptions in database: X
Total saved properties in database: X
Admin users: ['matt_pagoria1@baylor.edu']
```

---

## 🔧 **Step 5: Update App Configuration**

### **A. Update imports in `app.py`**

Find this line in your `app.py`:
```python
from user_accounts_manager import FileBasedUserManager
```

Replace with:
```python
from database_user_service import DatabaseUserManager
```

### **B. Update user manager initialization**

Find this line:
```python
user_manager = FileBasedUserManager()
```

Replace with:
```python
user_manager = DatabaseUserManager()
```

### **C. Add production configuration**

Add this to the top of `app.py`:
```python
import os
from production_config import get_config

# Load configuration
config = get_config()
app.config.from_object(config)
```

---

## 🧪 **Step 6: Test Locally**

### **A. Test with production database**
```bash
# Set environment to production
export FLASK_ENV=production
export $(cat .env.production | xargs)

# Run locally
python app.py
```

### **B. Test key functionality**
1. **Login/Registration:** Create a test account
2. **Property Analysis:** Run a property analysis
3. **Saved Properties:** Save and retrieve properties
4. **Subscription Management:** Test tier changes
5. **Admin Functions:** Test admin access

---

## 🚀 **Step 7: Deploy to Production**

### **A. Create App Spec for DigitalOcean App Platform**

Create `app.yaml`:
```yaml
name: handmehomes-production
services:
- name: web
  source_dir: /MYTOOL/webapp
  github:
    repo: your-github-username/your-repo-name
    branch: main
  run_command: gunicorn --worker-class gevent --workers 2 --bind 0.0.0.0:8080 app:app
  environment_slug: python
  instance_count: 1
  instance_size_slug: basic-xxs
  envs:
  - key: DATABASE_URL
    value: postgresql://doadmin:password@host:port/database
  - key: REDIS_URL
    value: redis://:password@host:port
  - key: FLASK_ENV
    value: production
  - key: SECRET_KEY
    value: your-secret-key
  - key: STRIPE_SECRET_KEY
    value: your-stripe-secret
  - key: STRIPE_PUBLISHABLE_KEY
    value: your-stripe-publishable
  - key: OPENAI_API_KEY
    value: your-openai-key
  http_port: 8080
  health_check:
    http_path: /api/system/health
  routes:
  - path: /
```

### **B. Deploy to App Platform**
1. Go to [DigitalOcean App Platform](https://cloud.digitalocean.com/apps)
2. Click **"Create App"**
3. **Source:** GitHub repository
4. **Branch:** main
5. **App Spec:** Upload your `app.yaml`
6. **Review & Deploy**

### **C. Configure Domain & SSL**
1. **Add Custom Domain:** your-domain.com
2. **SSL Certificate:** Automatic (Let's Encrypt)
3. **DNS Configuration:** Point A record to App Platform IP

---

## 🎣 **Step 8: Configure Stripe Webhooks**

### **A. Update Webhook URL**
1. Go to [Stripe Dashboard > Webhooks](https://dashboard.stripe.com/webhooks)
2. Edit your existing webhook
3. **Update URL:** `https://your-domain.com/api/stripe/webhook`
4. **Test webhook** with a small transaction

### **B. Update webhook secret**
```bash
# Update your .env.production
STRIPE_WEBHOOK_SECRET=whsec_your_new_webhook_secret
```

---

## 📊 **Step 9: Monitoring & Health Checks**

### **A. Health Check Endpoints**
- **System Health:** `https://your-domain.com/api/system/health`
- **Database Health:** `https://your-domain.com/api/infrastructure/health`
- **Performance:** `https://your-domain.com/api/infrastructure/performance`

### **B. Set Up Monitoring**
1. **DigitalOcean Monitoring:** Enable on all services
2. **Log Monitoring:** Check application logs
3. **Database Metrics:** Monitor connection pool usage
4. **Redis Metrics:** Monitor cache hit rates

---

## 🔧 **Step 10: Performance Optimization**

### **A. Database Optimization**
```sql
-- Create additional indexes if needed
CREATE INDEX CONCURRENTLY idx_users_created_at ON users(created_at);
CREATE INDEX CONCURRENTLY idx_saved_properties_created_at ON saved_properties(created_at);
CREATE INDEX CONCURRENTLY idx_subscriptions_created_at ON subscriptions(created_at);
```

### **B. Redis Caching**
Your app automatically uses Redis for:
- Session storage
- Cache management
- Rate limiting

### **C. Enable Gzip Compression**
Add to your `app.py`:
```python
from flask_compress import Compress
Compress(app)
```

---

## 🎯 **Success Checklist**

**Before going live:**
- [ ] Database migration completed
- [ ] All tests passing
- [ ] Stripe webhooks configured
- [ ] SSL certificate active
- [ ] Domain configured
- [ ] Health checks passing
- [ ] Monitoring enabled
- [ ] Backup strategy in place

**Production readiness:**
- [ ] Load testing completed
- [ ] Error handling tested
- [ ] Security review completed
- [ ] Documentation updated
- [ ] Team trained on new system

---

## 🆘 **Troubleshooting**

### **Common Issues:**

**1. Database Connection Error**
```bash
# Check DATABASE_URL format
echo $DATABASE_URL
# Should be: postgresql://user:pass@host:port/db?sslmode=require
```

**2. Redis Connection Error**
```bash
# Check REDIS_URL format
echo $REDIS_URL
# Should be: redis://:password@host:port
```

**3. Migration Failed**
```bash
# Check migration logs
cat migration.log

# Re-run migration with verbose logging
python migrate_to_postgres.py --db-url "$DATABASE_URL" --verbose
```

**4. Stripe Webhook Issues**
- Verify webhook URL is HTTPS
- Check webhook secret matches
- Test with Stripe CLI

---

## 📞 **Support**

**If you encounter issues:**
1. Check the migration logs
2. Verify all environment variables
3. Test database connections
4. Review health check endpoints

**Critical paths to test:**
- User registration/login
- Property analysis
- Payment processing
- Admin functions
- Performance under load

---

## 🎉 **You're Ready for Production!**

Once completed, your HandMeHomes application will be running on:
- **Scalable architecture** (App Platform)
- **Managed PostgreSQL** (reliable, backed up)
- **Redis caching** (fast performance)
- **SSL encryption** (secure)
- **Production monitoring** (observable)

Your application is now **enterprise-ready** and can handle significant traffic and growth! 🚀 