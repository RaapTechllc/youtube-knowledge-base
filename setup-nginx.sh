#!/bin/bash
# Setup Nginx reverse proxy for YouTube Knowledge Base API
# Run this script on the VPS at 72.61.12.89

set -e  # Exit on error

echo "🔧 Setting up Nginx reverse proxy..."

# Create Nginx configuration
cat > /etc/nginx/sites-available/yt-kb-api << 'EOF'
server {
    listen 80;
    server_name 72.61.12.89;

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
EOF

echo "✅ Configuration file created"

# Enable the site
ln -sf /etc/nginx/sites-available/yt-kb-api /etc/nginx/sites-enabled/
echo "✅ Site enabled"

# Test configuration
echo "🔍 Testing Nginx configuration..."
nginx -t

# Reload Nginx
echo "🔄 Reloading Nginx..."
systemctl reload nginx

echo "✅ Nginx setup complete!"
echo ""
echo "📊 Testing endpoints..."
echo ""

# Test health endpoint through Nginx
echo "Health check (via Nginx on port 80):"
curl -s http://localhost/health | python3 -m json.tool

echo ""
echo "✅ Nginx reverse proxy is working!"
echo ""
echo "Your API is now accessible at:"
echo "  - http://72.61.12.89/health"
echo "  - http://72.61.12.89/docs"
echo "  - http://72.61.12.89/nuggets"
echo ""
echo "🔐 Next step: Set up SSL with Let's Encrypt (requires a domain name)"
