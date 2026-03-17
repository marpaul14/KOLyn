#!/bin/bash
# ===========================================
# KOLyn Run Script
# Starts the KOLyn Slack bot
# ===========================================

set -e

# Check if venv exists
if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Run ./setup.sh first."
    exit 1
fi

# Check if .env exists
if [ ! -f ".env" ]; then
    echo ".env file not found. Run ./setup.sh first, then configure your .env file."
    exit 1
fi

# Activate virtual environment and start bot
source venv/bin/activate
echo "Starting KOLyn..."
python -m kolyn.bot
