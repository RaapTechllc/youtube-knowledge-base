# Production Deployment Guide

## Docker + VPS Deployment

### Prerequisites
- Docker and Docker Compose installed
- VPS with Ubuntu 22.04+ (DigitalOcean, Linode, Hetzner, etc.)
- Domain name (optional but recommended)

---

## Step 1: VPS Setup

### 1.1 Create VPS
- **Recommended**: 2 GB RAM, 1 vCPU, 50 GB SSD
- **Cost**: $12/month (DigitalOcean) or $5/month (Hetzner)
- **OS**: Ubuntu 22.04 LTS

### 1.2 Initial Server Setup
```bash
# SSH into your server
ssh root@your-server-ip

# Update system
apt update && apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Install Docker Compose
apt install docker-compose-plugin -y

# Create app user
adduser ytk
usermod -aG docker ytk
usermod -aG sudo ytk

# Switch to app user
su - ytk
```

---

## Step 2: Deploy Application

### 2.1 Clone Repository
```bash
git clone https://github.com/yourusername/yt-knowledge-base.git
cd yt-knowledge-base
```

### 2.2 Configure Environment
```bash
# Copy example env file
cp .env.example .env

# Edit with your values
nano .env
```

**Required Environment Variables**:
```bash
# Database
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-supabase-anon-key

# LLM Provider
OPENROUTER_API_KEY=sk-or-your-key-here
LLM_MODEL=google/gemini-3-flash-preview
EMBEDDING_MODEL=google/gemini-embedding-001

# API Security
API_KEY=$(openssl rand -hex 32)  # Generate strong key
API_PORT=8000
```

### 2.3 Build and Start
```bash
# Build image
docker compose build

# Start API server
docker compose up -d api

# Check logs
docker compose logs -f api

# Test
curl http://localhost:8000/health
```

---

## Step 3: Nginx Reverse Proxy (HTTPS)

### 3.1 Install Nginx
```bash
sudo apt install nginx certbot python3-certbot-nginx -y
```

### 3.2 Automated Setup (Recommended)

We've created setup scripts to automate the Nginx and SSL configuration:

**Option A: Automated setup with scripts**

1. Upload the setup scripts to your VPS:
```bash
# From your local machine
scp setup-nginx.sh root@72.61.12.89:/root/youtube-kb/
scp setup-ssl.sh root@72.61.12.89:/root/youtube-kb/
```

2. Run the Nginx setup script:
```bash
# On the VPS
cd /root/youtube-kb
chmod +x setup-nginx.sh setup-ssl.sh
sudo ./setup-nginx.sh
```

3. Configure your domain's DNS A record to point to your VPS IP (72.61.12.89)

4. Run the SSL setup script (requires domain name):
```bash
# On the VPS
sudo ./setup-ssl.sh yourdomain.cloud your-email@example.com
```

**Option B: Manual configuration**

If you prefer manual setup:

```bash
sudo nano /etc/nginx/sites-available/yt-kb-api
```

```nginx
server {
    listen 80;
    server_name api.yourdomain.com;

    # Increase timeout for long-running requests
    proxy_connect_timeout 600;
    proxy_send_timeout 600;
    proxy_read_timeout 600;
    send_timeout 600;

    # API endpoints
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket support (if needed in future)
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # Health check endpoint
    location /health {
        proxy_pass http://localhost:8000/health;
        proxy_set_header Host $host;
        access_log off;
    }

    # API docs
    location /docs {
        proxy_pass http://localhost:8000/docs;
        proxy_set_header Host $host;
    }

    # Logs
    access_log /var/log/nginx/yt-kb-api-access.log;
    error_log /var/log/nginx/yt-kb-api-error.log;
}
```

```bash
# Enable site
sudo ln -s /etc/nginx/sites-available/yt-kb-api /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx

# Get SSL certificate (requires domain)
sudo certbot --nginx -d api.yourdomain.com --email your-email@example.com --agree-tos --non-interactive --redirect
```

---

## Step 4: Automation (Optional)

### 4.1 Daily Ingestion
```bash
# Add cron job
crontab -e
```

```cron
# Run daily at 8 AM
0 8 * * * docker exec yt-kb-api python -m src.cli run --niche ai --days 1 >> /home/ytk/logs/ingest.log 2>&1
```

### 4.2 Enable Scheduler Service
```bash
# Start scheduler for automated tasks
docker compose --profile automation up -d scheduler
```

---

## Step 5: Monitoring

### 5.1 Health Checks
```bash
# Manual check
curl https://api.yourdomain.com/health

# Setup UptimeRobot or Better Uptime
# Monitor: https://api.yourdomain.com/health
# Interval: 5 minutes
```

### 5.2 Logs
```bash
# View API logs
docker compose logs -f api

# View all logs
docker compose logs -f

# Export logs
docker compose logs api > api-logs.txt
```

---

## Step 6: Updates

### 6.1 Pull Latest Code
```bash
cd /home/ytk/yt-knowledge-base
git pull origin main
```

### 6.2 Rebuild and Restart
```bash
docker compose build api
docker compose up -d api
docker compose logs -f api
```

---

## Cost Breakdown

| Service | Provider | Cost/Month |
|---------|----------|------------|
| VPS | Hetzner CPX11 | $5 |
| Domain | Namecheap | $1 |
| LLM (Gemini) | OpenRouter | $1-2 |
| **Total** | | **$7-8** |

---

## Security Checklist

- [ ] Strong API key generated (`openssl rand -hex 32`)
- [ ] Firewall enabled (`ufw allow 80,443,22/tcp`)
- [ ] HTTPS enabled via Let's Encrypt
- [ ] Non-root user running containers
- [ ] Environment variables in `.env` (not committed)
- [ ] Regular backups configured
- [ ] Rate limiting enabled (already in middleware)

---

## Troubleshooting

### API won't start
```bash
# Check logs
docker compose logs api

# Check if port is in use
sudo lsof -i :8000

# Restart
docker compose restart api
```

### Database connection error
```bash
# Test Supabase connection
docker exec yt-kb-api python -c "from src.db import get_client; print(get_client())"
```

### High memory usage
```bash
# Check resource usage
docker stats

# Limit memory in docker-compose.yml
services:
  api:
    mem_limit: 1g
```

---

## Backup Strategy

### Daily Supabase Backups
Supabase automatically backs up your database daily. For additional safety:

```bash
# Export nuggets
docker exec yt-kb-api python -c "
from src.db import get_client
import json
supabase = get_client()
nuggets = supabase.table('nuggets').select('*').execute()
with open('/app/logs/backup_nuggets.json', 'w') as f:
    json.dump(nuggets.data, f)
"
```

---

## Next Steps

Once deployed:
1. Test all API endpoints
2. Set up monitoring
3. Configure daily automation
4. Deploy frontend (see FRONTEND.md)

**Your API is now live!** 🚀
