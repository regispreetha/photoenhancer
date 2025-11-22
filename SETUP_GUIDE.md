# Setup Guide - Hybrid Photo Colorization System

Complete setup instructions for the Hybrid Photo Colorization System.

## Prerequisites

- Python 3.8 or higher
- 8GB+ RAM (16GB+ recommended for batch processing)
- NVIDIA GPU with CUDA support (optional but recommended)
- Anthropic API key (for Claude Vision features)

## Step-by-Step Installation

### 1. System Setup

#### Ubuntu/Debian
```bash
sudo apt update
sudo apt install python3-pip python3-venv git
sudo apt install libgl1-mesa-glx libglib2.0-0  # OpenCV dependencies
```

#### macOS
```bash
brew install python@3.11
```

#### Windows
- Install Python 3.8+ from python.org
- Install Git from git-scm.com

### 2. Project Setup

```bash
# Clone the repository
git clone <repository-url>
cd photoenhancer

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# Linux/macOS:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Upgrade pip
pip install --upgrade pip
```

### 3. Install Dependencies

```bash
# Install all requirements
pip install -r requirements.txt

# For GPU support (NVIDIA only)
# Install CUDA toolkit first: https://developer.nvidia.com/cuda-downloads
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

### 4. GPU Setup (Optional but Recommended)

#### Check GPU Availability
```bash
python -c "import torch; print('CUDA available:', torch.cuda.is_available())"
python -c "import torch; print('GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'None')"
```

#### Install NVIDIA Drivers (if needed)
```bash
# Ubuntu
ubuntu-drivers devices
sudo ubuntu-drivers autoinstall

# Check installation
nvidia-smi
```

### 5. API Configuration

#### Get Anthropic API Key
1. Visit https://console.anthropic.com/
2. Sign up or log in
3. Go to API Keys section
4. Create a new API key
5. Copy the key (starts with `sk-ant-`)

#### Configure Environment
```bash
# Copy environment template
cp .env.example .env

# Edit .env file
nano .env  # or use your preferred editor

# Add your API key:
ANTHROPIC_API_KEY=sk-ant-your-actual-key-here
```

### 6. Run Setup Wizard

```bash
python src/colorizer.py setup
```

This will:
- Verify API key configuration
- Check GPU availability
- Create necessary directories
- Download DeOldify model weights (first run only)

### 7. Test Installation

```bash
# Create test directory structure
mkdir -p input output

# Download a test image or use your own B&W photo
# Place it in ./input/

# Test local-only mode (no API key required)
python src/colorizer.py colorize -i ./input/test.jpg -o ./output/ --method local

# Test hybrid mode (requires API key)
python src/colorizer.py colorize -i ./input/test.jpg -o ./output/ --method hybrid

# Check results in ./output/
```

## Configuration

### Edit config.yaml

```bash
nano config.yaml
```

Important settings:

```yaml
cost_management:
  daily_budget: 5.00        # Adjust based on your needs
  monthly_budget: 25.00     # Total monthly budget
  alert_threshold: 0.80     # Alert at 80% budget usage

processing:
  max_image_size: 2048      # Max dimension (larger = slower)
  use_gpu: true             # Set to false if no GPU

business:
  watermark_text: "© Your Business Name"  # Customize
```

## First Use

### Basic Workflow

```bash
# 1. Create a client project
python src/colorizer.py create-project --client "Test Client"

# 2. Add photos to project
cp your_photos/*.jpg ./projects/Test_Client/input/

# 3. Process photos
python src/colorizer.py batch \
  -i ./projects/Test_Client/input/ \
  -o ./projects/Test_Client/output/ \
  --method hybrid \
  --max-cost 2.00

# 4. Review results
ls ./projects/Test_Client/output/

# 5. Check costs
python src/colorizer.py stats --period day
```

## Troubleshooting

### Common Issues

#### 1. "ANTHROPIC_API_KEY not set"
```bash
# Verify .env file exists and contains key
cat .env | grep ANTHROPIC_API_KEY

# Make sure you're in the project directory
pwd

# Re-run setup
python src/colorizer.py setup
```

#### 2. "No module named 'deoldify'"
```bash
# Reinstall requirements
pip install -r requirements.txt --force-reinstall

# Or install deoldify specifically
pip install deoldify
```

#### 3. GPU not detected
```bash
# Check CUDA installation
nvcc --version

# Reinstall PyTorch with CUDA
pip uninstall torch torchvision
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

# If no GPU, use CPU mode (slower but works)
# Edit config.yaml and set use_gpu: false
```

#### 4. Out of memory errors
```bash
# Reduce image size in config.yaml
processing:
  max_image_size: 1024  # Smaller size

# Or use CPU mode
processing:
  use_gpu: false

# Process fewer images at a time
```

#### 5. Slow processing
```bash
# Check if GPU is being used
python -c "import torch; print('Using GPU:', torch.cuda.is_available())"

# Reduce quality for faster processing
python src/colorizer.py colorize -i input.jpg -o output/ --quality draft

# Use local-only mode (fastest)
python src/colorizer.py colorize -i input.jpg -o output/ --method local
```

## Performance Optimization

### For Best Quality
```yaml
# config.yaml
processing:
  max_image_size: 2048
  jpeg_quality: 95
  use_gpu: true
```

### For Speed
```yaml
# config.yaml
processing:
  max_image_size: 1024
  jpeg_quality: 85
  use_gpu: true
```

### For Low Memory
```yaml
# config.yaml
processing:
  max_image_size: 1024
  use_gpu: false
  threads: 2
```

## Upgrading

```bash
# Pull latest changes
git pull origin main

# Update dependencies
pip install -r requirements.txt --upgrade

# Clear cache if needed
rm -rf cache/*
```

## Production Deployment

### For High Volume Usage

1. **Use GPU Server**: AWS EC2 g4dn instances or similar
2. **Increase Budgets**: Adjust in config.yaml
3. **Enable Monitoring**: Set up logging and alerts
4. **Backup Cache**: Regular cache backups for cost savings

### Recommended Server Specs
- CPU: 8+ cores
- RAM: 16GB+
- GPU: NVIDIA T4 or better (11GB VRAM)
- Storage: 100GB+ SSD
- Network: Fast internet for API calls

## Security Best Practices

1. **Never commit .env file** (already in .gitignore)
2. **Rotate API keys** regularly
3. **Set budget limits** to prevent overuse
4. **Secure client data** with proper permissions
5. **Use HTTPS** for any web deployments

## Getting Help

### Check Logs
```bash
# View application logs (if enabled)
tail -f logs/colorizer.log
```

### System Info
```bash
# Python version
python --version

# Installed packages
pip list

# GPU info
nvidia-smi
```

### Test Components
```bash
# Test API connection
python src/colorizer.py analyze -i test.jpg

# Test local colorization
python src/colorizer.py colorize -i test.jpg -o output/ --method local

# View cost stats
python src/colorizer.py stats
```

## Next Steps

1. ✅ Read the [README.md](README.md) for detailed usage
2. ✅ Try example workflows
3. ✅ Configure business settings
4. ✅ Process your first batch
5. ✅ Set up cost monitoring

---

For additional support, contact the Blooming Tree Financials development team.
