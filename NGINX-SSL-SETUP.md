# Nginx & SSL Setup Guide

## Current Status

- VPS: 72.61.12.89
- Docker container running API on port 8000
- Nginx v1.24.0 installed
- Certbot v2.9.0 installed
- API health endpoint: http://72.61.12.89:8000/health ✅

## What's Been Done

1. ✅ Nginx and Certbot installed on VPS
2. ✅ Created automated setup scripts:
   - `setup-nginx.sh` - Sets up reverse proxy
   - `setup-ssl.sh` - Configures SSL with Let's Encrypt
3. ✅ Updated DEPLOYMENT.md with detailed instructions

## Next Steps

### Step 1: Upload Setup Scripts

From your local machine, upload the scripts to the VPS:

```bash
scp setup-nginx.sh root@72.61.12.89:/root/youtube-kb/
scp setup-ssl.sh root@72.61.12.89:/root/youtube-kb/
```

### Step 2: Set Up Nginx Reverse Proxy

SSH into your VPS and run:

```bash
ssh root@72.61.12.89
cd /root/youtube-kb
chmod +x setup-nginx.sh setup-ssl.sh
./setup-nginx.sh
```

This will:
- Create Nginx configuration for reverse proxy
- Enable the site
- Test configuration
- Reload Nginx
- Make API accessible on port 80

After this, your API will be accessible at:
- http://72.61.12.89/health
- http://72.61.12.89/docs
- http://72.61.12.89/nuggets

### Step 3: Choose Your Domain Names

You mentioned you have two .cloud domains from Hostinger. Here are naming recommendations:

**Recommended Setup:**
- **API**: `api.yourdomain.cloud` or `yt-api.yourdomain.cloud`
- **Frontend** (future): `app.yourdomain.cloud` or `yourdomain.cloud`

**Alternative Descriptive Names:**
- API: `kb-api.yourdomain.cloud`, `nuggets-api.yourdomain.cloud`
- Frontend: `knowledge.yourdomain.cloud`, `insights.yourdomain.cloud`

### Step 4: Configure DNS

In your Hostinger dashboard:

1. Go to DNS settings for your chosen domain
2. Add an A record:
   - **Type**: A
   - **Host**: `@` (for root) or `api` (for subdomain)
   - **Value**: `72.61.12.89`
   - **TTL**: 3600 (or default)

Example for `api.yourdomain.cloud`:
```
Type: A
Host: api
Points to: 72.61.12.89
TTL: 3600
```

Wait 5-10 minutes for DNS propagation, then verify:
```bash
# On your local machine
nslookup api.yourdomain.cloud
# Should show 72.61.12.89
```

### Step 5: Set Up SSL with Let's Encrypt

Once DNS is configured, run the SSL setup script on the VPS:

```bash
# SSH into VPS
ssh root@72.61.12.89
cd /root/youtube-kb

# Run SSL setup
./setup-ssl.sh api.yourdomain.cloud your-email@example.com
```

This will:
- Verify DNS points to your server
- Update Nginx configuration with your domain
- Obtain SSL certificate from Let's Encrypt
- Configure automatic HTTP → HTTPS redirect
- Test the HTTPS endpoint

### Step 6: Verify Everything Works

After SSL setup completes:

```bash
# Test HTTPS endpoint
curl https://api.yourdomain.cloud/health

# Test API docs
# Visit in browser: https://api.yourdomain.cloud/docs

# Test nuggets endpoint
curl -H "X-API-Key: your-api-key-here" https://api.yourdomain.cloud/nuggets?limit=5
```

## What These Scripts Do

### setup-nginx.sh
- Creates Nginx configuration file for reverse proxy
- Configures proper headers and timeouts
- Sets up health check and API docs routes
- Enables the site in Nginx
- Tests and reloads Nginx
- Verifies API is accessible through port 80

### setup-ssl.sh
- Validates DNS configuration
- Updates Nginx config with domain name
- Obtains SSL certificate from Let's Encrypt
- Configures automatic certificate renewal
- Sets up HTTP → HTTPS redirect
- Tests HTTPS endpoint

## Troubleshooting

### DNS not resolving
```bash
# Check DNS propagation
dig +short api.yourdomain.cloud
nslookup api.yourdomain.cloud

# Wait 5-10 minutes and try again
```

### Certbot fails
```bash
# Make sure port 80 is accessible
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Check Nginx is running
sudo systemctl status nginx

# Verify DNS points to your server
dig +short api.yourdomain.cloud
```

### Can't access API
```bash
# Check Docker container is running
docker ps

# Check Nginx is running
sudo systemctl status nginx

# Check Nginx configuration
sudo nginx -t

# View Nginx error logs
sudo tail -f /var/log/nginx/error.log
```

## SSL Certificate Auto-Renewal

Certbot automatically sets up a renewal timer. To verify:

```bash
# Test renewal (dry run)
sudo certbot renew --dry-run

# Check renewal timer
sudo systemctl status certbot.timer
```

Certificates will auto-renew before they expire (every 90 days).

## Security Notes

- SSL certificate is free from Let's Encrypt
- Automatic HTTP → HTTPS redirect enabled
- Rate limiting already configured in API middleware
- Consider setting up firewall rules:
  ```bash
  sudo ufw allow 22/tcp   # SSH
  sudo ufw allow 80/tcp   # HTTP
  sudo ufw allow 443/tcp  # HTTPS
  sudo ufw enable
  ```

## Cost

- Domain: Free (.cloud from Hostinger)
- SSL Certificate: Free (Let's Encrypt)
- VPS: Already running ($5-12/month)
- Total additional cost: $0

## Final Architecture

```
User Request
    ↓
HTTPS (443) → Nginx Reverse Proxy
    ↓
HTTP (80) → Nginx Reverse Proxy → Docker Container (8000)
    ↓                                      ↓
API Response ←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←┘
```

With SSL:
- External: https://api.yourdomain.cloud
- Internal: http://localhost:8000 (Docker)

## Questions?

If you encounter any issues:
1. Check the logs: `sudo tail -f /var/log/nginx/error.log`
2. Verify Docker is running: `docker ps`
3. Test health endpoint: `curl http://localhost:8000/health`
4. Review [DEPLOYMENT.md](DEPLOYMENT.md) for detailed troubleshooting
