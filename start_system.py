#!/usr/bin/env python3
"""
Simple startup script for Multi-Agent Code Analysis & Documentation System
This script starts the system with minimal dependencies for testing
"""

import os
import sys
import subprocess
import time

def check_dependencies():
    """Check if required dependencies are installed"""
    required_packages = [
        "fastapi",
        "uvicorn", 
        "sqlalchemy",
        "pydantic",
        "python-multipart",
        "python-jose",
        "passlib",
        "python-dotenv"
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"❌ Missing required packages: {', '.join(missing_packages)}")
        print("📦 Installing missing packages...")
        subprocess.run([sys.executable, "-m", "pip", "install"] + missing_packages)
    
    print("✅ All required packages are available")

def setup_environment():
    """Set up environment variables"""
    env_vars = {
        "DATABASE_URL": "sqlite:///./code_analysis.db",
        "SECRET_KEY": "your-super-secret-jwt-key-change-in-production",
        "ALGORITHM": "HS256",
        "ACCESS_TOKEN_EXPIRE_MINUTES": "30",
        "MAX_FILE_SIZE_MB": "100",
        "UPLOAD_DIR": "./uploads",
        "TEMP_DIR": "./temp",
        "DEBUG": "True",
        "CORS_ORIGINS": '["http://localhost:3000", "http://127.0.0.1:3000"]'
    }
    
    for key, value in env_vars.items():
        if key not in os.environ:
            os.environ[key] = value
    
    print("✅ Environment variables set")

def create_directories():
    """Create necessary directories"""
    directories = ["uploads", "temp", "logs"]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
    
    print("✅ Directories created")

def start_backend():
    """Start the FastAPI backend"""
    print("🚀 Starting FastAPI backend...")
    
    try:
        # Start the backend server
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "backend.main:app", 
            "--reload", 
            "--host", "0.0.0.0", 
            "--port", "8000"
        ])
    except KeyboardInterrupt:
        print("\n🛑 Backend server stopped")
    except Exception as e:
        print(f"❌ Error starting backend: {e}")

def main():
    """Main function"""
    print("🎯 Multi-Agent Code Analysis & Documentation System")
    print("=" * 50)
    
    # Check dependencies
    check_dependencies()
    
    # Setup environment
    setup_environment()
    
    # Create directories
    create_directories()
    
    print("\n🌐 Starting system...")
    print("📡 Backend will be available at: http://localhost:8000")
    print("📚 API documentation at: http://localhost:8000/api/docs")
    print("🛑 Press Ctrl+C to stop the server")
    print("=" * 50)
    
    # Start backend
    start_backend()

if __name__ == "__main__":
    main()
