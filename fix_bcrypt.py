#!/usr/bin/env python3
"""
Fix script for bcrypt compatibility issues
"""

import subprocess
import sys
import os

def fix_bcrypt_issue():
    """Fix bcrypt compatibility issues"""
    print("🔧 Fixing bcrypt compatibility issues...")
    
    try:
        # Uninstall old bcrypt versions
        print("🗑️  Uninstalling old bcrypt...")
        subprocess.run([sys.executable, "-m", "pip", "uninstall", "bcrypt", "-y"], 
                      capture_output=True)
        
        # Install compatible versions
        print("📦 Installing compatible bcrypt...")
        packages = [
            "bcrypt>=4.0.0",
            "passlib[bcrypt]>=1.7.4"
        ]
        
        for package in packages:
            subprocess.run([sys.executable, "-m", "pip", "install", package], check=True)
            print(f"✅ Installed {package}")
        
        print("🎉 bcrypt compatibility fix completed!")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to fix bcrypt: {e}")
        return False

def test_bcrypt():
    """Test bcrypt functionality"""
    print("🧪 Testing bcrypt functionality...")
    
    try:
        from passlib.context import CryptContext
        
        # Create context
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        
        # Test password hashing
        test_password = "testpassword123"
        hashed = pwd_context.hash(test_password)
        
        # Test password verification
        is_valid = pwd_context.verify(test_password, hashed)
        
        if is_valid:
            print("✅ bcrypt is working correctly!")
            return True
        else:
            print("❌ bcrypt verification failed")
            return False
            
    except Exception as e:
        print(f"❌ bcrypt test failed: {e}")
        return False

def main():
    """Main function"""
    print("🔧 bcrypt Compatibility Fix")
    print("=" * 40)
    
    # Fix bcrypt
    if not fix_bcrypt_issue():
        print("❌ Failed to fix bcrypt compatibility")
        return False
    
    # Test bcrypt
    if not test_bcrypt():
        print("❌ bcrypt test failed")
        return False
    
    print("\n🎉 All fixes applied successfully!")
    print("🚀 You can now run: python main.py")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
