# Usage Examples - Hybrid Photo Colorization System

Practical examples and workflows for common use cases.

## Table of Contents
- [Basic Operations](#basic-operations)
- [Client Projects](#client-projects)
- [Batch Processing](#batch-processing)
- [Cost Management](#cost-management)
- [Business Workflows](#business-workflows)
- [Advanced Usage](#advanced-usage)

## Basic Operations

### Example 1: Single Image Colorization

```bash
# Simple colorization (hybrid mode)
python src/colorizer.py colorize \
  -i ./input/family_photo_1920s.jpg \
  -o ./output/

# This creates:
# - ./output/family_photo_1920s_colorized.jpg (colorized image)
# - ./output/family_photo_1920s_comparison.jpg (before/after)
```

### Example 2: Local-Only Mode (Free)

```bash
# Use DeOldify without Claude Vision (no API costs)
python src/colorizer.py colorize \
  -i ./input/portrait.jpg \
  -o ./output/ \
  --method local
```

### Example 3: Premium Quality

```bash
# Best quality for important restoration
python src/colorizer.py colorize \
  -i ./input/wedding_photo_1945.jpg \
  -o ./output/ \
  --method premium \
  --quality premium
```

### Example 4: Analysis Only

```bash
# Analyze photo without colorizing (cheap, just for insights)
python src/colorizer.py analyze \
  -i ./input/vintage_car.jpg \
  -o ./analysis_results.json

# Returns:
# - Historical period identification
# - Color recommendations with RGB values
# - Confidence assessment
# Cost: ~$0.01
```

## Client Projects

### Example 5: Complete Client Workflow

```bash
# 1. Create client project
python src/colorizer.py create-project --client "Anderson Family"

# 2. Add client photos
cp ~/client_photos/*.jpg ./projects/Anderson_Family/input/

# 3. Process with budget limit
python src/colorizer.py batch \
  -i ./projects/Anderson_Family/input/ \
  -o ./projects/Anderson_Family/output/ \
  --method hybrid \
  --max-cost 15.00

# 4. Create watermarked previews for client review
for img in ./projects/Anderson_Family/output/*_colorized.jpg; do
  python src/colorizer.py watermark \
    -i "$img" \
    -o "./projects/Anderson_Family/previews/$(basename $img)" \
    --position bottom_right
done

# 5. Check processing costs
python src/colorizer.py stats --period day

# 6. Review metadata and results
cat ./projects/Anderson_Family/output/batch_metadata.json
```

### Example 6: Wedding Photo Package

```bash
# Create project
python src/colorizer.py create-project --client "Smith_Wedding_1955"

# Process with premium quality
python src/colorizer.py batch \
  -i ./projects/Smith_Wedding_1955/input/ \
  -o ./projects/Smith_Wedding_1955/output/ \
  --method premium

# Generate invoice
# (Metadata auto-generated in ./projects/Smith_Wedding_1955/metadata/)
```

## Batch Processing

### Example 7: Process Entire Directory

```bash
# Basic batch
python src/colorizer.py batch \
  -i ./family_archive/ \
  -o ./colorized_archive/ \
  --method hybrid

# With recursive subdirectory processing
python src/colorizer.py batch \
  -i ./old_photos/ \
  -o ./colorized/ \
  --method hybrid \
  --recursive
```

### Example 8: Large Archive with Cost Control

```bash
# Process 500 photos with $20 budget
python src/colorizer.py batch \
  -i ./archive_1950s/ \
  -o ./colorized_1950s/ \
  --method hybrid \
  --max-cost 20.00

# System will:
# - Process images in order
# - Stop when $20 limit reached
# - Show which images were processed
# - Provide cost breakdown
```

### Example 9: Two-Phase Processing

```bash
# Phase 1: Quick local processing for all images
python src/colorizer.py batch \
  -i ./photos/ \
  -o ./phase1_local/ \
  --method local

# Phase 2: Enhance selected important images with Claude Vision
python src/colorizer.py colorize \
  -i ./photos/important_portrait.jpg \
  -o ./phase2_premium/ \
  --method premium

python src/colorizer.py colorize \
  -i ./photos/family_gathering.jpg \
  -o ./phase2_premium/ \
  --method premium
```

## Cost Management

### Example 10: Budget-Aware Workflow

```bash
# Check current budget status
python src/colorizer.py stats --period month

# Estimate costs before processing
# (The batch command shows estimates before starting)
python src/colorizer.py batch \
  -i ./photos/ \
  -o ./output/ \
  --method hybrid
# Shows: "Estimated cost: $2.45 for 50 images"

# Process with strict budget
python src/colorizer.py batch \
  -i ./photos/ \
  -o ./output/ \
  --method hybrid \
  --max-cost 2.50
```

### Example 11: Monthly Budget Management

```bash
# Week 1: Process client project A
python src/colorizer.py batch \
  -i ./client_a/ \
  -o ./output_a/ \
  --max-cost 8.00

# Check remaining budget
python src/colorizer.py stats --period month
# Output: "Monthly: $8.23 / $25.00 (33%)"

# Week 2: Process client project B
python src/colorizer.py batch \
  -i ./client_b/ \
  -o ./output_b/ \
  --max-cost 10.00

# Week 3-4: Use remaining budget
# Budget automatically enforced via config.yaml settings
```

### Example 12: Cost Reporting

```bash
# Daily report
python src/colorizer.py stats --period day

# Weekly report
python src/colorizer.py stats --period week

# Monthly report
python src/colorizer.py stats --period month

# All-time report
python src/colorizer.py stats --period all
```

## Business Workflows

### Example 13: Preview Package for Client

```bash
# 1. Process images
python src/colorizer.py batch \
  -i ./client_photos/ \
  -o ./processed/

# 2. Create watermarked previews
mkdir -p ./client_preview
for img in ./processed/*_colorized.jpg; do
  python src/colorizer.py watermark \
    -i "$img" \
    -o "./client_preview/$(basename $img)"
done

# 3. Send ./client_preview/ to client for review

# 4. After approval, deliver final versions (without watermarks)
# Final images are in ./processed/
```

### Example 14: High-Volume Professional Service

```bash
# Daily workflow for photo restoration service

# Morning: Process overnight uploads
python src/colorizer.py batch \
  -i ./incoming/$(date +%Y-%m-%d)/ \
  -o ./processed/$(date +%Y-%m-%d)/ \
  --method hybrid \
  --max-cost 5.00  # Daily budget

# Afternoon: Premium requests
python src/colorizer.py batch \
  -i ./premium_queue/ \
  -o ./premium_output/ \
  --method premium \
  --max-cost 3.00

# Evening: Generate reports
python src/colorizer.py stats --period day > ./reports/$(date +%Y-%m-%d).txt
```

### Example 15: Multi-Client Management

```bash
#!/bin/bash
# process_clients.sh - Daily client processing script

CLIENTS=("Smith" "Johnson" "Williams" "Brown")
DAILY_BUDGET_PER_CLIENT=3.00

for client in "${CLIENTS[@]}"; do
  echo "Processing $client..."

  python src/colorizer.py batch \
    -i "./projects/${client}/input/" \
    -o "./projects/${client}/output/" \
    --method hybrid \
    --max-cost $DAILY_BUDGET_PER_CLIENT

  # Create previews
  mkdir -p "./projects/${client}/previews/"
  for img in "./projects/${client}/output/"*_colorized.jpg; do
    if [ -f "$img" ]; then
      python src/colorizer.py watermark \
        -i "$img" \
        -o "./projects/${client}/previews/$(basename $img)"
    fi
  done
done

# Generate daily report
python src/colorizer.py stats --period day
```

## Advanced Usage

### Example 16: Quality Comparison

```bash
# Create output directories
mkdir -p comparison/{local,hybrid,premium}

# Process same image with different methods
IMAGE="./input/test_portrait.jpg"

python src/colorizer.py colorize \
  -i "$IMAGE" \
  -o ./comparison/local/ \
  --method local

python src/colorizer.py colorize \
  -i "$IMAGE" \
  -o ./comparison/hybrid/ \
  --method hybrid

python src/colorizer.py colorize \
  -i "$IMAGE" \
  -o ./comparison/premium/ \
  --method premium

# Compare results visually
ls -lh comparison/*/
```

### Example 17: Historical Photo Series

```bash
# Process photos from specific decade with consistent settings

# 1920s photos
python src/colorizer.py batch \
  -i ./decades/1920s/ \
  -o ./colorized/1920s/ \
  --method hybrid

# 1950s photos
python src/colorizer.py batch \
  -i ./decades/1950s/ \
  -o ./colorized/1950s/ \
  --method hybrid

# 1970s photos
python src/colorizer.py batch \
  -i ./decades/1970s/ \
  -o ./colorized/1970s/ \
  --method hybrid

# Claude Vision will automatically detect period-appropriate colors
```

### Example 18: Integration with External Tools

```bash
# Export metadata for external processing
python src/colorizer.py batch \
  -i ./input/ \
  -o ./output/ \
  --method hybrid

# Metadata saved to: ./output/batch_metadata.json

# Use with jq for analysis
cat ./output/batch_metadata.json | jq '.total_cost'
cat ./output/batch_metadata.json | jq '.results[] | select(.success == true) | .metadata.colorization_method'

# Import to spreadsheet
# batch_metadata.json contains all processing details
```

### Example 19: Automated Workflow with Cron

```bash
# Add to crontab (crontab -e):

# Process incoming photos daily at 2 AM
0 2 * * * cd /path/to/photoenhancer && ./venv/bin/python src/colorizer.py batch -i ./incoming/ -o ./processed/$(date +\%Y-\%m-\%d)/ --method hybrid --max-cost 5.00

# Generate weekly report on Mondays at 9 AM
0 9 * * 1 cd /path/to/photoenhancer && ./venv/bin/python src/colorizer.py stats --period week > ./reports/weekly_$(date +\%Y-\%m-\%d).txt

# Monthly budget reset notification
0 0 1 * * cd /path/to/photoenhancer && ./venv/bin/python src/colorizer.py stats --period month | mail -s "Monthly Photo Processing Report" accounting@company.com
```

### Example 20: Custom Configuration per Project

```bash
# Create project-specific config
cp config.yaml ./projects/VIP_Client/config.yaml

# Edit for higher quality
nano ./projects/VIP_Client/config.yaml
# Set: max_image_size: 4096, jpeg_quality: 100

# Run with custom config (you'd need to modify the code to support this,
# or manually copy config before processing)

# Alternative: Use environment variables
MAX_IMAGE_SIZE=4096 python src/colorizer.py batch \
  -i ./projects/VIP_Client/input/ \
  -o ./projects/VIP_Client/output/ \
  --method premium
```

## Performance Tips

### Tip 1: Optimize for Speed
```bash
# Use local-only for quick turnaround
python src/colorizer.py batch -i ./photos/ -o ./output/ --method local

# Reduce image size in config.yaml:
# max_image_size: 1024 (faster)
```

### Tip 2: Optimize for Quality
```bash
# Use premium method with high quality
python src/colorizer.py batch -i ./photos/ -o ./output/ --method premium --quality premium

# Increase image size in config.yaml:
# max_image_size: 2048 or 4096 (slower but better)
```

### Tip 3: Optimize for Cost
```bash
# Use local-only when possible
# Enable caching (already on by default)
# Set strict budget limits

# Process in stages:
# 1. Local for all images
# 2. Hybrid for important ones
# 3. Premium for critical pieces only
```

---

## Quick Reference

### Common Commands

```bash
# Single image
python src/colorizer.py colorize -i input.jpg -o ./output/

# Directory
python src/colorizer.py batch -i ./photos/ -o ./output/

# Analysis only
python src/colorizer.py analyze -i input.jpg

# Cost stats
python src/colorizer.py stats --period month

# Create project
python src/colorizer.py create-project --client "Client Name"

# Watermark
python src/colorizer.py watermark -i input.jpg -o output.jpg
```

### Method Comparison

| Method | Speed | Quality | Cost | Use Case |
|--------|-------|---------|------|----------|
| local | Fast | Good | Free | High volume, standard quality |
| hybrid | Medium | Excellent | $0.01-0.05 | Recommended for most projects |
| premium | Slower | Best | $0.05-0.15 | Critical restorations |

---

For more information, see [README.md](README.md) and [SETUP_GUIDE.md](SETUP_GUIDE.md).
