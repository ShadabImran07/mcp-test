#!/usr/bin/env python3
"""
Quick fix script for missing dependencies
Run this script to install missing packages
"""

import subprocess
import sys
import os

def install_package(package):
    """Install a package using pip"""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        print(f"✅ Successfully installed {package}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install {package}: {e}")
        return False

def main():
    print("🔧 Installing missing dependencies...")
    
    # List of packages that might be missing
    packages = [
        "python-jose[cryptography]",
        "passlib[bcrypt]",
        "python-multipart",
        "email-validator",
        "pydantic-settings"
    ]
    
    success_count = 0
    for package in packages:
        if install_package(package):
            success_count += 1
    
    print(f"\n📊 Installation Summary:")
    print(f"✅ Successfully installed: {success_count}/{len(packages)} packages")
    
    if success_count == len(packages):
        print("🎉 All dependencies installed successfully!")
        print("🚀 You can now run: python main.py")
    else:
        print("⚠️  Some packages failed to install. Please check the errors above.")
        print("💡 Try running: pip install -r requirements-minimal.txt")

if __name__ == "__main__":
    main()
