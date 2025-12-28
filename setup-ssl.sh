#!/bin/bash
# Setup SSL with Let's Encrypt for YouTube Knowledge Base API
# Run this script on the VPS at 72.61.12.89
#
# PREREQUISITES:
# 1. Domain name pointed to this server (72.61.12.89)
# 2. Nginx already configured and running
# 3. Port 80 accessible from the internet
#
# USAGE:
#   ./setup-ssl.sh yourdomain.cloud your-email@example.com

set -e  # Exit on error

# Check arguments
if [ $# -lt 2 ]; then
    echo "Usage: $0 <domain-name> <email>"
    echo ""
    echo "Example:"
    echo "  $0 api.yourdomain.cloud admin@example.com"
    echo ""
    exit 1
fi

DOMAIN=$1
EMAIL=$2

echo "🔐 Setting up SSL for $DOMAIN..."
echo ""

# Validate domain points to this server
echo "🔍 Checking DNS configuration..."
SERVER_IP="72.61.12.89"
DOMAIN_IP=$(dig +short $DOMAIN | tail -n1)

if [ -z "$DOMAIN_IP" ]; then
    echo "❌ ERROR: Domain $DOMAIN does not resolve to any IP"
    echo "Please configure your DNS A record to point to $SERVER_IP"
    exit 1
fi

if [ "$DOMAIN_IP" != "$SERVER_IP" ]; then
    echo "⚠️  WARNING: Domain $DOMAIN resolves to $DOMAIN_IP"
    echo "Expected: $SERVER_IP"
    echo ""
    read -p "Continue anyway? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo "✅ DNS looks good: $DOMAIN -> $DOMAIN_IP"
echo ""

# Update Nginx configuration to use domain name
echo "📝 Updating Nginx configuration with domain name..."
sed -i "s/server_name .*/server_name $DOMAIN;/" /etc/nginx/sites-available/yt-kb-api

# Test configuration
nginx -t
systemctl reload nginx

echo "✅ Nginx configuration updated"
echo ""

# Obtain SSL certificate
echo "🔐 Obtaining SSL certificate from Let's Encrypt..."
echo ""
certbot --nginx -d $DOMAIN --email $EMAIL --agree-tos --non-interactive --redirect

echo ""
echo "✅ SSL certificate installed successfully!"
echo ""

# Test HTTPS
echo "🧪 Testing HTTPS endpoint..."
curl -s https://$DOMAIN/health | python3 -m json.tool

echo ""
echo "🎉 SSL setup complete!"
echo ""
echo "Your API is now accessible with HTTPS at:"
echo "  - https://$DOMAIN/health"
echo "  - https://$DOMAIN/docs"
echo "  - https://$DOMAIN/nuggets"
echo ""
echo "HTTP traffic will automatically redirect to HTTPS."
echo ""
echo "📅 Certificate auto-renewal:"
echo "  Certbot will automatically renew your certificate before it expires."
echo "  Check renewal status: certbot renew --dry-run"
