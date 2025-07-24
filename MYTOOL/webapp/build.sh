#!/bin/bash

# Railway build script for HandMeHomes
set -e

echo "🚂 Starting Railway build for HandMeHomes..."

# Create virtual environment
python -m venv --copies /opt/venv
source /opt/venv/bin/activate

# Upgrade pip and install build tools
pip install --upgrade pip setuptools wheel

# Set PostgreSQL environment variables
export LDFLAGS="-L/usr/lib -L/usr/local/lib"
export CPPFLAGS="-I/usr/include -I/usr/local/include"
export PKG_CONFIG_PATH="/usr/lib/pkgconfig:/usr/local/lib/pkgconfig"

echo "📦 Installing PostgreSQL dependencies..."

# Try multiple approaches for psycopg2 with better error handling
echo "🔧 Attempting to install psycopg2-binary..."

# First, try the exact version from requirements_stable.txt
if pip install psycopg2-binary==2.9.7 --no-cache-dir --no-build-isolation; then
    echo "✅ psycopg2-binary 2.9.7 installed successfully"
elif pip install psycopg2-binary==2.9.5 --no-cache-dir --no-build-isolation; then
    echo "✅ psycopg2-binary 2.9.5 installed successfully"
elif pip install psycopg2-binary==2.9.9 --no-cache-dir --no-build-isolation; then
    echo "✅ psycopg2-binary 2.9.9 installed successfully"
elif pip install psycopg2-binary --no-cache-dir --no-build-isolation; then
    echo "✅ psycopg2-binary (latest) installed successfully"
elif pip install psycopg2==2.9.7 --no-cache-dir --no-build-isolation; then
    echo "✅ psycopg2 2.9.7 installed successfully"
else
    echo "⚠️ All psycopg2 installation attempts failed, trying alternative approach..."
    
    # Try installing system dependencies first
    echo "🔧 Installing additional system dependencies..."
    apt-get update && apt-get install -y --no-install-recommends \
        libpq-dev \
        postgresql-client \
        build-essential \
        python3-dev \
        && apt-get clean \
        && rm -rf /var/lib/apt/lists/*
    
    # Try again with system dependencies installed
    if pip install psycopg2-binary==2.9.7 --no-cache-dir --no-build-isolation; then
        echo "✅ psycopg2-binary 2.9.7 installed successfully after system deps"
    elif pip install psycopg2-binary --no-cache-dir --no-build-isolation; then
        echo "✅ psycopg2-binary (latest) installed successfully after system deps"
    else
        echo "❌ Failed to install psycopg2-binary, trying psycopg2 from source..."
        pip install psycopg2==2.9.7 --no-cache-dir --no-build-isolation
        echo "✅ psycopg2 installed from source"
    fi
fi

echo "📦 Installing remaining requirements..."
# Use the fixed requirements file that excludes psycopg2-binary
pip install -r requirements_railway_fixed.txt --no-cache-dir

echo "✅ Build completed successfully!"
echo "🔍 Testing psycopg2 import..."
python test_psycopg2.py

echo "🎉 HandMeHomes build ready for deployment!" 