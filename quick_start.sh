#!/bin/bash
# Quick Start Script for Hybrid Photo Colorization System
# Blooming Tree Financials

set -e  # Exit on error

echo "=========================================="
echo "Hybrid Photo Colorization System"
echo "Quick Start Setup"
echo "=========================================="
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "✓ Python $python_version detected"
echo ""

# Create virtual environment
echo "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "ℹ Virtual environment already exists"
fi
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
echo "✓ Virtual environment activated"
echo ""

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip --quiet
echo "✓ pip upgraded"
echo ""

# Install dependencies
echo "Installing dependencies..."
echo "This may take several minutes..."
pip install -r requirements.txt --quiet
echo "✓ Dependencies installed"
echo ""

# Create directories
echo "Creating project directories..."
mkdir -p input output cache models logs projects
echo "✓ Directories created"
echo ""

# Setup environment file
if [ ! -f ".env" ]; then
    echo "Setting up environment file..."
    cp .env.example .env
    echo "✓ .env file created"
    echo ""
    echo "⚠️  IMPORTANT: Edit .env and add your ANTHROPIC_API_KEY"
    echo "   You can get an API key from: https://console.anthropic.com/"
    echo ""
else
    echo "ℹ .env file already exists"
    echo ""
fi

# Check for API key
if grep -q "your_anthropic_api_key_here" .env 2>/dev/null; then
    echo "⚠️  WARNING: Please set your ANTHROPIC_API_KEY in .env file"
    echo ""
fi

# Check GPU
echo "Checking GPU availability..."
python3 -c "import torch; print('✓ GPU Available:', torch.cuda.is_available()); print('  GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'None (CPU mode)')" 2>/dev/null || echo "ℹ PyTorch not installed yet - will check after setup"
echo ""

echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo ""
echo "1. Set your API key in .env file:"
echo "   nano .env"
echo ""
echo "2. Run the setup wizard:"
echo "   source venv/bin/activate"
echo "   python src/colorizer.py setup"
echo ""
echo "3. Try a test image:"
echo "   python src/colorizer.py colorize -i input/test.jpg -o output/"
echo ""
echo "4. View help:"
echo "   python src/colorizer.py --help"
echo ""
echo "For detailed documentation, see README.md"
echo "=========================================="
