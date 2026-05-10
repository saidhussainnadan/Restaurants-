#!/usr/bin/env python3
"""
Setup and Run Script
Installs dependencies, creates database, seeds data, and starts the server
"""
import subprocess
import sys
import os

def run_command(cmd, description):
    """Run a shell command and print status."""
    print(f"\n🔄 {description}...")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"✅ {description} completed")
        return True
    else:
        print(f"❌ {description} failed:")
        print(result.stderr)
        return False

def main():
    print("=" * 60)
    print("🚀 Restaurant WhatsApp AI - Setup & Run")
    print("=" * 60)

    # Check Python version
    if sys.version_info < (3, 9):
        print("❌ Python 3.9+ required")
        sys.exit(1)

    # Install dependencies
    # if not run_command("pip install -r requirements.txt", "Installing dependencies"):
    #     print("⚠️  Some dependencies may require manual installation")

    # Create database and seed
    print("\n🔄 Setting up database...")
    from database.seed import seed_database
    seed_database()

    # Start server
    print("\n🚀 Starting FastAPI server...")
    print("📱 API Docs: http://localhost:8000/docs")
    print("🖥️  Dashboard: Open dashboard/index.html in browser")
    print("\nPress Ctrl+C to stop\n")

    subprocess.run([sys.executable, "main.py"])

if __name__ == "__main__":
    main()
