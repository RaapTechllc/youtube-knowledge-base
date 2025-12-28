#!/bin/bash
# Deploy YouTube Knowledge Base to VPS

VPS_IP="72.61.12.89"
VPS_USER="root"
VPS_DIR="/root/youtube-kb"

echo "🚀 Deploying to VPS at $VPS_IP"

# Step 1: Create .env file on VPS
echo "📝 Setting up environment variables..."
scp -o StrictHostKeyChecking=no .env "$VPS_USER@$VPS_IP:$VPS_DIR/.env"

# Step 2: Build Docker image
echo "🏗️  Building Docker image..."
ssh -o StrictHostKeyChecking=no "$VPS_USER@$VPS_IP" "cd $VPS_DIR && docker compose build api"

# Step 3: Start the container
echo "🐳 Starting Docker container..."
ssh -o StrictHostKeyChecking=no "$VPS_USER@$VPS_IP" "cd $VPS_DIR && docker compose up -d api"

# Step 4: Wait for health check
echo "⏳ Waiting for API to be healthy..."
sleep 10

# Step 5: Check status
echo "🔍 Checking deployment status..."
ssh -o StrictHostKeyChecking=no "$VPS_USER@$VPS_IP" "cd $VPS_DIR && docker compose ps"

# Step 6: Test health endpoint
echo "🏥 Testing health endpoint..."
ssh -o StrictHostKeyChecking=no "$VPS_USER@$VPS_IP" "curl -s http://localhost:8000/health"

echo ""
echo "✅ Deployment complete!"
echo "API URL: http://$VPS_IP:8000"
echo "API Docs: http://$VPS_IP:8000/docs"
