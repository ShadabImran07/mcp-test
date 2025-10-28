#!/bin/bash

# Production deployment script for Multi-Agent Code Analysis & Documentation System

echo "🚀 Deploying Multi-Agent Code Analysis & Documentation System to production..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose."
    exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ .env file not found. Please create it from config.env.example"
    exit 1
fi

# Build and start all services
echo "🏗️  Building and starting all services..."
docker-compose up -d --build

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 15

# Check if services are running
echo "🔍 Checking service status..."
docker-compose ps

# Run database migrations
echo "🔄 Running database migrations..."
docker-compose exec backend python -c "
from backend.core.database import engine, Base
Base.metadata.create_all(bind=engine)
print('Database tables created successfully!')
"

echo "✅ Deployment completed successfully!"
echo ""
echo "🔗 Application URLs:"
echo "   Frontend: http://localhost:3000"
echo "   Backend: http://localhost:8000"
echo "   API Docs: http://localhost:8000/api/docs"
echo ""
echo "📊 To view logs: docker-compose logs -f"
echo "🛑 To stop: docker-compose down"
echo "🔄 To restart: docker-compose restart"
