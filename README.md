# Hybrid Photo Colorization System

Professional photo colorization combining local AI models with Claude Vision API for intelligent, cost-effective results.

**Developed for Blooming Tree Financials**

## 🌟 Features

### Multi-Model Approach
- **Local DeOldify**: Free, GPU-accelerated base colorization
- **Claude Vision API**: Intelligent color analysis with historical context
- **Hybrid Processing**: Best of both worlds - quality + cost efficiency
- **Flexible Quality Levels**: Draft (local), Standard (hybrid), Premium (cloud-enhanced)

### Cost Optimization
- **Smart Caching**: Reuse Claude Vision analysis results
- **Budget Management**: Daily and monthly spending limits with alerts
- **Batch Processing**: Efficient handling of multiple images
- **Automatic Fallback**: Graceful degradation when budgets are exceeded

### Business Features
- **Client Project Management**: Organized folder structures
- **Watermarking**: Professional branding for previews
- **Invoice Generation**: Automated billing reports
- **Cost Tracking**: Detailed expense reports for accounting

### Professional Quality
- **Image Preprocessing**: Denoising, enhancement, optimization
- **Historical Accuracy**: Period-appropriate color palettes
- **Comparison Views**: Side-by-side before/after images
- **Batch Operations**: Process entire folders efficiently

## 📋 Requirements

- Python 3.8+
- CUDA-capable GPU (optional, recommended for faster processing)
- Anthropic API key (for Claude Vision features)

## 🚀 Quick Start

### 1. Installation

```bash
# Clone the repository
git clone <repository-url>
cd photoenhancer

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env and add your API key
# ANTHROPIC_API_KEY=your_key_here

# Run setup wizard
python src/colorizer.py setup
```

### 3. Basic Usage

```bash
# Colorize a single image
python src/colorizer.py colorize -i ./input/photo.jpg -o ./output/

# Colorize a directory (hybrid mode)
python src/colorizer.py colorize -i ./input/ -o ./output/ --method hybrid

# Batch process with cost limit
python src/colorizer.py batch -i ./input/ -o ./output/ --max-cost 10.00

# Analyze only (no colorization)
python src/colorizer.py analyze -i ./input/photo.jpg
```

## 📚 Detailed Usage

### Processing Methods

**Local Only** (Free)
```bash
python src/colorizer.py colorize -i input.jpg -o output/ --method local
```
- Uses DeOldify model exclusively
- No API costs
- Good results for most images
- Fastest processing

**Hybrid** (Recommended - $0.01-0.05/image)
```bash
python src/colorizer.py colorize -i input.jpg -o output/ --method hybrid
```
- Claude Vision analyzes historical context
- DeOldify performs colorization with insights
- Best quality-to-cost ratio
- Intelligent color selection

**Premium** ($0.05-0.15/image)
```bash
python src/colorizer.py colorize -i input.jpg -o output/ --method premium
```
- Advanced Claude Vision analysis
- Enhanced post-processing
- Highest quality output
- Best for critical projects

### Batch Processing

Process entire directories:
```bash
# Basic batch
python src/colorizer.py batch -i ./family_photos/ -o ./colorized/

# With cost limit
python src/colorizer.py batch -i ./photos/ -o ./output/ --max-cost 15.00

# Recursive (include subdirectories)
python src/colorizer.py batch -i ./archive/ -o ./output/ --recursive
```

### Cost Management

```bash
# View cost statistics
python src/colorizer.py stats --period month

# View daily stats
python src/colorizer.py stats --period day

# Configure budgets in config.yaml
cost_management:
  daily_budget: 5.00
  monthly_budget: 25.00
  alert_threshold: 0.80  # Alert at 80%
```

### Client Projects

```bash
# Create client project structure
python src/colorizer.py create-project --client "Smith Family"

# This creates:
# ./projects/Smith_Family/
#   ├── input/          # Place original photos here
#   ├── output/         # Colorized results
#   ├── previews/       # Watermarked previews
#   ├── final/          # Final delivery
#   └── metadata/       # Project info and reports
```

### Watermarking

```bash
# Add watermark to image
python src/colorizer.py watermark -i input.jpg -o watermarked.jpg

# Configure watermark in config.yaml
business:
  watermark_text: "© Your Business Name"
  watermark_opacity: 0.3
```

## 💰 Cost Analysis

### Typical Costs

| Method | Cost per Image | Use Case |
|--------|---------------|----------|
| Local | $0.00 | High volume, standard quality |
| Hybrid | $0.01-0.05 | Recommended for most projects |
| Premium | $0.05-0.15 | Critical/archival restoration |

### Cost Breakdown

**Hybrid Method** (~$0.02/image):
- Claude Vision analysis: ~1500 input tokens × $3/M = $0.0045
- Claude Vision output: ~500 tokens × $15/M = $0.0075
- DeOldify processing: $0 (local)
- **Total: ~$0.012 per image**

**Example Projects**:
- 100 family photos (hybrid): $1-5
- 500 photo archive (local): $0
- 50 premium restorations: $2.50-7.50

### Budget Optimization Tips

1. **Use Local First**: Test with local-only mode, upgrade selected images
2. **Enable Caching**: Analysis results are reused for similar images
3. **Batch Processing**: More efficient API usage
4. **Set Budget Limits**: Automatic cost control
5. **Smart Fallback**: System automatically switches to local when budget exceeded

## 🏗️ Architecture

```
photo-colorizer/
├── src/
│   ├── colorizer.py              # Main CLI interface
│   ├── models/
│   │   ├── claude_analyzer.py    # Claude Vision integration
│   │   └── local_deoldify.py     # DeOldify wrapper
│   ├── processors/
│   │   ├── image_preprocessor.py # Image optimization
│   │   └── batch_processor.py    # Batch operations
│   └── utils/
│       ├── cost_tracker.py       # Cost monitoring
│       ├── cache_manager.py      # Result caching
│       └── business_features.py  # Business tools
├── config.yaml                   # Configuration
├── .env                          # API keys (private)
└── requirements.txt              # Dependencies
```

## 🔧 Configuration

### config.yaml

```yaml
# Cost Management
cost_management:
  daily_budget: 5.00
  monthly_budget: 25.00
  alert_threshold: 0.80
  auto_downgrade: true
  cache_duration_days: 30

# Processing Settings
processing:
  max_image_size: 2048
  jpeg_quality: 95
  use_gpu: true
  threads: 4

# Business Features
business:
  watermark_enabled: false
  watermark_text: "© Blooming Tree Financials"
  client_folders: true
  billing_integration: true
```

## 📊 Examples

### Example 1: Family Photo Restoration

```bash
# Create project
python src/colorizer.py create-project --client "Johnson Family"

# Place photos in ./projects/Johnson_Family/input/

# Process with hybrid method
python src/colorizer.py batch \
  -i ./projects/Johnson_Family/input/ \
  -o ./projects/Johnson_Family/output/ \
  --method hybrid \
  --max-cost 10.00

# Generate invoice
# (Metadata automatically saved to ./projects/Johnson_Family/metadata/)
```

### Example 2: Large Archive Migration

```bash
# Estimate costs first
python src/colorizer.py batch \
  -i ./archive/ \
  -o ./colorized_archive/ \
  --method local  # Free for initial pass

# Then enhance selected images
python src/colorizer.py colorize \
  -i ./archive/important_photo.jpg \
  -o ./premium/ \
  --method premium
```

### Example 3: Client Preview Package

```bash
# Process images
python src/colorizer.py batch -i ./client_photos/ -o ./output/

# Create watermarked previews
python src/colorizer.py watermark \
  -i ./output/colorized_photo.jpg \
  -o ./previews/preview.jpg

# Client reviews, then deliver final versions without watermarks
```

## 🔌 Integration

### n8n Workflow Integration

The system exports JSON metadata for easy integration with n8n:

```javascript
// n8n HTTP Request Node
POST /colorize
{
  "input_path": "/path/to/photo.jpg",
  "method": "hybrid",
  "max_cost": 5.00
}
```

### FlowiseAI Chatflow

Use the CLI as a tool in FlowiseAI chatflows for automated processing.

## 📈 Performance

- **Local Processing**: 2-5 seconds per image (GPU), 10-30 seconds (CPU)
- **Hybrid Analysis**: +1-2 seconds per image (Claude Vision API)
- **Batch Throughput**: 100 images in ~5-10 minutes (hybrid mode, GPU)

## 🛠️ Troubleshooting

### GPU Not Detected

```bash
# Check CUDA availability
python -c "import torch; print(torch.cuda.is_available())"

# Install CUDA-enabled PyTorch
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

### API Key Issues

```bash
# Verify API key is set
python -c "import os; print('Key set:', bool(os.getenv('ANTHROPIC_API_KEY')))"

# Test API connection
python src/colorizer.py analyze -i test_image.jpg
```

### Out of Memory

```bash
# Reduce max image size in config.yaml
processing:
  max_image_size: 1024  # Smaller images

# Use CPU mode
processing:
  use_gpu: false
```

## 📝 Development Roadmap

- [ ] Real-time web interface
- [ ] Mobile app integration
- [ ] Advanced color correction tools
- [ ] ML-powered quality assessment
- [ ] Cloud deployment options

## 🤝 Contributing

This is a private project for Blooming Tree Financials. For questions or issues, please contact the development team.

## 📄 License

Proprietary - © Blooming Tree Financials

## 🙏 Acknowledgments

- **DeOldify**: Jason Antic's excellent colorization model
- **Anthropic**: Claude Vision API for intelligent analysis
- **PyTorch**: Deep learning framework

## 📞 Support

For technical support or feature requests, contact the Blooming Tree Financials technical team.

---

**Version**: 1.0.0
**Last Updated**: 2024-11-22
**Maintained by**: Blooming Tree Financials Development Team
