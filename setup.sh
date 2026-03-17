#!/bin/bash
# ===========================================
# KOLyn Setup Script
# Run this once to set up everything
# ===========================================

set -e

echo "=========================================="
echo "  KOLyn Setup"
echo "=========================================="
echo ""

# Check Python version
echo "[1/5] Checking Python..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version 2>&1)
    echo "  Found: $PYTHON_VERSION"
else
    echo "  ERROR: Python 3 is not installed."
    echo "  Please install Python 3.11+ from https://www.python.org/downloads/"
    exit 1
fi

# Create virtual environment
echo ""
echo "[2/5] Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "  Created venv/"
else
    echo "  venv/ already exists, skipping"
fi

# Activate and install dependencies
echo ""
echo "[3/5] Installing dependencies..."
source venv/bin/activate
pip install --upgrade pip > /dev/null 2>&1
pip install -r requirements.txt
echo "  Dependencies installed!"

# Install Playwright browsers
echo ""
echo "[4/5] Installing browser for web scraping..."
python -m playwright install chromium
echo "  Chromium browser installed!"

# Create .env file if it doesn't exist
echo ""
echo "[5/5] Checking configuration..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "  Created .env file from template"
    echo ""
    echo "=========================================="
    echo "  IMPORTANT: Configure your .env file!"
    echo "=========================================="
    echo ""
    echo "  Open the .env file and add your API keys:"
    echo "    1. ANTHROPIC_API_KEY (from https://console.anthropic.com/settings/keys)"
    echo "    2. SLACK_BOT_TOKEN   (from your Slack App settings)"
    echo "    3. SLACK_APP_TOKEN   (from your Slack App settings)"
    echo ""
    echo "  See README.md for step-by-step instructions."
else
    echo "  .env file already exists"
fi

echo ""
echo "=========================================="
echo "  Setup complete!"
echo "=========================================="
echo ""
echo "  Next steps:"
echo "    1. Edit .env with your API keys (if not done yet)"
echo "    2. Run: ./run.sh"
echo ""
