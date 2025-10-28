#!/bin/bash

# Setup script for Multi-Agent Code Analysis & Documentation System

echo "🚀 Setting up Multi-Agent Code Analysis & Documentation System..."

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed. Please install Node.js 16 or higher."
    exit 1
fi

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker."
    exit 1
fi

# Create virtual environment
echo "📦 Creating Python virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install Python dependencies
echo "📥 Installing Python dependencies..."
pip install -r requirements.txt

# Install frontend dependencies
echo "📥 Installing frontend dependencies..."
cd frontend
npm install
cd ..

# Create necessary directories
echo "📁 Creating necessary directories..."
mkdir -p uploads temp logs

# Copy environment file
if [ ! -f .env ]; then
    echo "📋 Creating environment file..."
    cp config.env.example .env
    echo "⚠️  Please update .env file with your configuration"
fi

# Start database services
echo "🗄️  Starting database services..."
docker-compose up -d postgres redis

# Wait for database to be ready
echo "⏳ Waiting for database to be ready..."
sleep 10

# Run database migrations
echo "🔄 Running database migrations..."
python -c "
from backend.core.database import engine, Base
Base.metadata.create_all(bind=engine)
print('Database tables created successfully!')
"

echo "✅ Setup completed successfully!"
echo ""
echo "🎯 Next steps:"
echo "1. Update .env file with your configuration"
echo "2. Start the backend: uvicorn backend.main:app --reload"
echo "3. Start the frontend: cd frontend && npm start"
echo "4. Visit http://localhost:3000 to access the application"
echo ""
echo "📚 Documentation: Check README.md for more details"
