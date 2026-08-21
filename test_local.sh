#!/bin/bash
# Quick test script for local development

set -e

echo "=== Hermes Railway Local Test ==="

# Check Python
python3 --version

# Check if virtual env exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate
source venv/bin/activate

# Install deps
echo "Installing dependencies..."
pip install -r requirements.txt

# Check for Hermes installation
echo "Checking Hermes installation..."
if python -c "import hermes" 2>/dev/null; then
    echo "✅ Hermes package found"
    hermes --version
else
    echo "⚠️ Hermes package not installed"
    echo "Install with: pip install hermes-agent"
    echo "Or from source: pip install -e /path/to/hermes-source"
fi

# Check env vars
echo ""
echo "Environment variables:"
echo "  GEMINI_API_KEY: ${GEMINI_API_KEY:+SET}"
echo "  OPENROUTER_API_KEY: ${OPENROUTER_API_KEY:+SET}"
echo "  TELEGRAM_BOT_TOKEN: ${TELEGRAM_BOT_TOKEN:+SET}"
echo "  HERMES_CONFIG_DIR: ${HERMES_CONFIG_DIR:-NOT SET}"

# Test FastAPI import
echo ""
echo "Testing FastAPI import..."
python -c "from fastapi import FastAPI; print('✅ FastAPI OK')"
python -c "import uvicorn; print('✅ Uvicorn OK')"

echo ""
echo "=== Test Complete ==="
echo "To run: export GEMINI_API_KEY=xxx OPENROUTER_API_KEY=xxx && python hermes_wrapper.py"