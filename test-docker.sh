#!/bin/bash
# Docker API Test Script

echo "🧪 Testing Docker API Deployment"
echo "================================"

# Function to wait for API
wait_for_api() {
    echo "⏳ Waiting for API to start..."
    for i in {1..30}; do
        if curl -s http://localhost:8000/health > /dev/null 2>&1; then
            echo "✅ API is ready!"
            return 0
        fi
        sleep 2
    done
    echo "❌ API failed to start"
    return 1
}

# Test 1: Health Check
echo ""
echo "Test 1: Health Check"
echo "-------------------"
response=$(curl -s http://localhost:8000/health)
if echo "$response" | grep -q "healthy"; then
    echo "✅ Health check passed"
    echo "   Response: $response"
else
    echo "❌ Health check failed"
    echo "   Response: $response"
    exit 1
fi

# Test 2: Search
echo ""
echo "Test 2: Search Query"
echo "-------------------"
API_KEY="test-key-123"
response=$(curl -s "http://localhost:8000/api/search?api_key=$API_KEY&q=AI&limit=3")
count=$(echo "$response" | grep -o '"count":[0-9]*' | head -1 | cut -d':' -f2)
if [ ! -z "$count" ]; then
    echo "✅ Search passed - Found $count results"
else
    echo "❌ Search failed"
    echo "   Response: $response"
fi

# Test 3: Nuggets List
echo ""
echo "Test 3: List Nuggets"
echo "-------------------"
response=$(curl -s "http://localhost:8000/api/nuggets?api_key=$API_KEY&limit=5")
nugget_count=$(echo "$response" | grep -o '"count":[0-9]*' | head -1 | cut -d':' -f2)
if [ ! -z "$nugget_count" ]; then
    echo "✅ Nuggets list passed - $nugget_count nuggets"
else
    echo "❌ Nuggets list failed"
fi

# Test 4: CLI Status
echo ""
echo "Test 4: CLI Status Command"
echo "-------------------------"
docker exec yt-kb-api python -m src.cli status > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "✅ CLI status command works"
else
    echo "❌ CLI status command failed"
fi

# Summary
echo ""
echo "================================"
echo "🎉 All tests completed!"
echo ""
echo "API URL: http://localhost:8000"
echo "API Docs: http://localhost:8000/docs"
echo "Container logs: docker compose logs -f api"
