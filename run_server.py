#!/usr/bin/env python3
"""
Server startup script for the Transparency System
Handles proper Python path configuration and environment setup
"""

import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.absolute()
src_path = project_root / "src"

# Add src directory to Python path so imports work correctly
sys.path.insert(0, str(src_path))

# Set environment variables if not already set
if not os.getenv("APP_ENC_KEY"):
    print("⚠️  Setting default APP_ENC_KEY for development")
    # Generate a proper 32-byte base64 encoded key for Fernet encryption
    import base64
    import secrets
    key_bytes = secrets.token_bytes(32)
    base64_key = base64.urlsafe_b64encode(key_bytes).decode()
    os.environ["APP_ENC_KEY"] = base64_key
    print(f"🔑 Generated encryption key: {base64_key[:20]}...")

if not os.getenv("JWT_SECRET_KEY"):
    print("⚠️  Setting default JWT_SECRET_KEY for development")
    os.environ["JWT_SECRET_KEY"] = "dev_jwt_secret_key_for_development_only"

# Change to src directory for proper relative imports
os.chdir(src_path)

def main():
    """Start the FastAPI server"""
    try:
        import uvicorn
        print("🚀 Starting Transparency System API Server...")
        print(f"📁 Project root: {project_root}")
        print(f"📁 Source path: {src_path}")
        print(f"🔧 Current working directory: {os.getcwd()}")
        
        # Import the app - use absolute imports since we're in src directory
        from api.main import app
        print("✅ API application loaded successfully")
        
        # Start the server
        print("🌐 Starting server on http://0.0.0.0:8000")
        print("📚 API Documentation available at http://0.0.0.0:8000/docs")
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            log_level="info"
        )
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("💡 Make sure all dependencies are installed: pip install -r src/requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Server startup failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
