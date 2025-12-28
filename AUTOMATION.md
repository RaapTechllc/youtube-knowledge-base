# YouTube Knowledge Base - Automation & Scheduling

Complete automation system for running the YouTube Knowledge Base pipeline on autopilot.

## Features

- **Docker Containerization**: Portable, reproducible deployments
- **Automated Pipeline**: Ingest → Extract → Digest → Email
- **Flexible Scheduling**: Interval-based or time-based execution
- **Email Delivery**: Resend API integration for digest distribution
- **Health Monitoring**: Automatic system health checks and alerts
- **Error Notifications**: Admin alerts for pipeline failures

---

## Quick Start

### 1. Configure Environment

Copy the example environment file and fill in your values:

```bash
cp .env.example .env
```

Required configuration:
- `SUPABASE_URL` & `SUPABASE_KEY`
- `OPENROUTER_API_KEY` (or `ANTHROPIC_API_KEY` + `OPENAI_API_KEY`)
- `RESEND_API_KEY` & `RESEND_FROM_EMAIL`
- `EMAIL_RECIPIENTS` & `ADMIN_EMAILS`

### 2. Build Docker Image

```bash
docker-compose build
```

### 3. Start Automated Scheduler

```bash
docker-compose up -d
```

The scheduler will:
- Run the full pipeline every 24 hours (configurable)
- Perform health checks every 6 hours
- Send digest emails to subscribers
- Alert admins of any errors

---

## Architecture

### Pipeline Flow

```
┌─────────────┐
│   Ingest    │ ← Fetch new videos & transcripts
└──────┬──────┘
       │
┌──────▼──────┐
│   Extract   │ ← Extract insights with Claude Opus 4.5
└──────┬──────┘
       │
┌──────▼──────┐
│   Digest    │ ← Generate Morning Brew-style newsletter
└──────┬──────┘
       │
┌──────▼──────┐
│    Email    │ ← Deliver via Resend API
└─────────────┘
```

### Components

**[src/automation/pipeline.py](src/automation/pipeline.py)** - Pipeline orchestration
- `run_full_pipeline()` - Execute complete pipeline
- `run_pipeline_with_retry()` - Retry logic for failures

**[src/automation/scheduler.py](src/automation/scheduler.py)** - Scheduling engine
- `start_scheduler()` - Main scheduler loop
- Configurable intervals or specific times

**[src/automation/notifications.py](src/automation/notifications.py)** - Email delivery
- `send_digest_email()` - Send newsletter to subscribers
- `send_error_notification()` - Alert admins of failures

**[src/automation/health.py](src/automation/health.py)** - Health monitoring
- `check_database_health()` - Database connectivity
- `check_pipeline_freshness()` - Pipeline execution recency
- `check_nugget_extraction_rate()` - Extraction performance

---

## Configuration Options

### Schedule Settings

**Interval-based** (run every N hours):
```bash
SCHEDULE_INTERVAL_HOURS=24
```

**Time-based** (run at specific time daily):
```bash
SCHEDULE_TIME=09:00
```

### Pipeline Settings

```bash
PIPELINE_NICHE=ai              # Which niche to process
PIPELINE_DAYS=7                # Days to look back for new videos
SEND_DIGEST_EMAIL=true         # Whether to send emails
```

### Health Monitoring

```bash
HEALTH_CHECK_INTERVAL_HOURS=6  # Hours between health checks
```

### Email Configuration

```bash
RESEND_API_KEY=re_xxx          # Resend API key
RESEND_FROM_EMAIL=digest@yourdomain.com
EMAIL_RECIPIENTS=user1@example.com,user2@example.com
ADMIN_EMAILS=admin@example.com
```

---

## Docker Commands

### Run Full Pipeline Once

```bash
# Ingest
docker-compose run --rm ingest

# Extract
docker-compose run --rm extract

# Digest
docker-compose run --rm digest
```

### Manual Pipeline Execution

```bash
docker-compose run --rm yt-kb python -m src.automation.pipeline
```

### View Logs

```bash
# Live logs
docker-compose logs -f

# Scheduler logs
docker-compose logs yt-kb

# Last 100 lines
docker-compose logs --tail=100 yt-kb
```

### Health Check

```bash
docker-compose run --rm yt-kb python -c "from src.automation.health import run_health_checks; print(run_health_checks())"
```

---

## Local Development (Without Docker)

### 1. Install Dependencies

```bash
pip install -e .
```

### 2. Run Scheduler Locally

```bash
python -m src.automation.scheduler
```

### 3. Run Single Pipeline

```bash
python -c "from src.automation.pipeline import run_full_pipeline; run_full_pipeline(niche='ai')"
```

---

## Deployment

### Recommended: Cloud VM (DigitalOcean, Linode, etc.)

1. **Provision VM** (Ubuntu 22.04, 2GB RAM minimum)

2. **Install Docker**:
```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
```

3. **Clone Repository**:
```bash
git clone your-repo-url youtube-kb
cd youtube-kb
```

4. **Configure Environment**:
```bash
cp .env.example .env
nano .env  # Fill in your credentials
```

5. **Start Services**:
```bash
docker-compose up -d
```

6. **Set Up Auto-Restart**:
```bash
docker update --restart=always youtube-knowledge-base
```

### Alternative: Kubernetes

See [k8s/README.md](k8s/README.md) for Kubernetes deployment instructions.

---

## Monitoring & Maintenance

### View System Status

```bash
docker ps  # Check container status
docker logs yt-kb --tail=50  # Recent logs
```

### Health Checks

The system automatically runs health checks every 6 hours:
- Database connectivity
- Pipeline freshness (last run within 48h)
- Extraction rate (% of videos processed)

Admins receive email alerts if any checks fail.

### Manual Health Check

```bash
docker-compose run --rm yt-kb python -m src.automation.health
```

### Update Code

```bash
git pull
docker-compose build
docker-compose up -d
```

---

## Troubleshooting

### Pipeline Not Running

**Check scheduler logs**:
```bash
docker-compose logs yt-kb
```

**Verify environment variables**:
```bash
docker-compose run --rm yt-kb env | grep SCHEDULE
```

### Emails Not Sending

**Test Resend API key**:
```bash
curl -X POST https://api.resend.com/emails \
  -H "Authorization: Bearer $RESEND_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"from":"onboarding@resend.dev","to":"test@example.com","subject":"Test","html":"<p>Test</p>"}'
```

**Check email configuration**:
```bash
docker-compose run --rm yt-kb env | grep EMAIL
```

### Database Connection Issues

**Test Supabase connection**:
```bash
docker-compose run --rm yt-kb python -c "from src.db import get_client; print(get_client().table('niches').select('*').execute())"
```

---

## Cost Estimates

**For 1 niche, daily runs**:
- Claude Opus 4.5 API: ~$5-15/month (extraction)
- OpenAI Embeddings: ~$1-2/month
- Resend emails: Free tier (100 emails/day)
- Server (DigitalOcean): $12/month (2GB VM)

**Total**: ~$18-30/month

---

## Security Best Practices

1. **Never commit `.env`** - Use `.env.example` as template
2. **Rotate API keys** - Regularly update credentials
3. **Restrict email recipients** - Only send to verified addresses
4. **Monitor logs** - Check for suspicious activity
5. **Update dependencies** - Keep packages up to date

---

## Support

For issues or questions:
- GitHub Issues: [your-repo/issues](https://github.com/your-repo/issues)
- Documentation: [README.md](README.md)
- Email: your-email@example.com
