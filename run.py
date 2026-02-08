#!/usr/bin/env python3
"""
Flight Chatbot Setup and Runner
"""
import os
import subprocess
import sys
from pathlib import Path

def create_env_file():
    """Create .env file from template if it doesn't exist"""
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if not env_file.exists() and env_example.exists():
        print("Creating .env file from template...")
        with open(env_example, 'r') as f:
            content = f.read()
        
        with open(env_file, 'w') as f:
            f.write(content)
        
        print("✅ .env file created! Please edit it with your API keys.")
        return False
    return True

def check_dependencies():
    """Check if required packages are installed"""
    try:
        import fastapi
        import uvicorn
        import openai
        import requests
        import pandas
        print("✅ All dependencies are installed!")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Installing dependencies...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        return True

def main():
    print("🛩️ Flight Information Chatbot Setup")
    print("=" * 40)
    
    # Check and create env file
    env_ready = create_env_file()
    
    # Check dependencies
    deps_ready = check_dependencies()
    
    if env_ready and deps_ready:
        print("\n🚀 Starting the Flight Chatbot...")
        print("Open your browser and go to: http://localhost:8000")
        print("Press Ctrl+C to stop the server")
        print("-" * 40)
        
        # Start the server
        os.system("python main.py")
    else:
        print("\n⚠️ Please set up your .env file with API keys and run this script again.")
        print("You can run the chatbot without API keys in demo mode!")

if __name__ == "__main__":
    main()
