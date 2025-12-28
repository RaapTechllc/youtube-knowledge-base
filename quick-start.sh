#!/bin/bash
# YouTube Knowledge Base - Quick Start Script

echo "🚀 YouTube Knowledge Base - Quick Start"
echo "========================================"

# Check Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found. Please install Docker first."
    exit 1
fi

echo "✅ Docker found"

# Check .env file
if [ ! -f .env ]; then
    echo "❌ .env file not found. Copy .env.example and configure it first."
    exit 1
fi

echo "✅ .env file found"

# Build and start
echo ""
echo "📦 Building Docker image..."
docker compose build api

echo ""
echo "🚀 Starting API server..."
docker compose up -d api

echo ""
echo "⏳ Waiting for server to be ready..."
sleep 5

# Test health
if curl -s http://localhost:8000/health | grep -q "healthy"; then
    echo "✅ API is healthy!"
    echo ""
    echo "📊 System Status:"
    docker compose ps
    echo ""
    echo "🎉 Success! Your API is running at http://localhost:8000"
    echo ""
    echo "📚 Next steps:"
    echo "  - View logs: docker compose logs -f api"
    echo "  - Test search: curl 'http://localhost:8000/api/search?api_key=YOUR_KEY&q=AI'"
    echo "  - View docs: http://localhost:8000/docs"
    echo "  - Check status: python -m src.cli status"
else
    echo "❌ Health check failed. Check logs with: docker compose logs api"
    exit 1
fi
