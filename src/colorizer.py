"""
Main CLI interface for the Hybrid Photo Colorization System.
Professional photo colorization combining local AI and Claude Vision.
"""

import click
import yaml
from pathlib import Path
from dotenv import load_dotenv
import os
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from models.claude_analyzer import ClaudeVisionAnalyzer
from models.local_deoldify import LocalDeOldifyColorizer
from processors.image_preprocessor import ImagePreprocessor
from processors.batch_processor import BatchProcessor
from utils.cost_tracker import CostTracker
from utils.cache_manager import CacheManager
from utils.business_features import BusinessFeatures


# Load environment variables
load_dotenv()

# Configuration
CONFIG_PATH = Path("config.yaml")
DEFAULT_CONFIG = {
    'cost_management': {
        'daily_budget': 5.0,
        'monthly_budget': 25.0,
        'alert_threshold': 0.80
    },
    'processing': {
        'max_image_size': 2048,
        'jpeg_quality': 95,
        'use_gpu': True
    },
    'business': {
        'watermark_enabled': False,
        'watermark_text': '© Blooming Tree Financials'
    }
}


def load_config() -> dict:
    """Load configuration from YAML file."""
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, 'r') as f:
            return yaml.safe_load(f)
    return DEFAULT_CONFIG


def initialize_components(config: dict):
    """Initialize all system components."""
    # Get API key
    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        click.echo("⚠️  Warning: ANTHROPIC_API_KEY not set. Claude Vision features will be unavailable.")
        click.echo("   Set your API key in .env file or export ANTHROPIC_API_KEY=your_key")

    # Initialize components
    cost_tracker = CostTracker(
        daily_budget=config['cost_management']['daily_budget'],
        monthly_budget=config['cost_management']['monthly_budget'],
        alert_threshold=config['cost_management']['alert_threshold']
    )

    cache_manager = CacheManager(
        max_age_days=config['cost_management'].get('cache_duration_days', 30)
    )

    claude_analyzer = ClaudeVisionAnalyzer(
        api_key=api_key or "dummy_key",
        cost_tracker=cost_tracker,
        cache_manager=cache_manager
    ) if api_key else None

    local_colorizer = LocalDeOldifyColorizer(
        use_gpu=config['processing']['use_gpu']
    )

    preprocessor = ImagePreprocessor(
        max_size=config['processing']['max_image_size'],
        jpeg_quality=config['processing']['jpeg_quality']
    )

    batch_processor = BatchProcessor(
        preprocessor=preprocessor,
        claude_analyzer=claude_analyzer,
        local_colorizer=local_colorizer,
        cost_tracker=cost_tracker,
        cache_manager=cache_manager
    )

    business = BusinessFeatures(
        watermark_text=config['business'].get('watermark_text')
    )

    return {
        'cost_tracker': cost_tracker,
        'cache_manager': cache_manager,
        'claude_analyzer': claude_analyzer,
        'local_colorizer': local_colorizer,
        'preprocessor': preprocessor,
        'batch_processor': batch_processor,
        'business': business
    }


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """
    Hybrid Photo Colorization System

    Professional photo colorization combining local AI models with Claude Vision API
    for intelligent, cost-effective results.

    Developed for Blooming Tree Financials
    """
    pass


@cli.command()
@click.option('--input', '-i', 'input_path', required=True, type=click.Path(exists=True),
              help='Input image or directory')
@click.option('--output', '-o', 'output_dir', type=click.Path(), default='./output',
              help='Output directory')
@click.option('--method', '-m', type=click.Choice(['local', 'hybrid', 'premium']),
              default='hybrid', help='Processing method')
@click.option('--quality', '-q', type=click.Choice(['draft', 'standard', 'premium']),
              default='standard', help='Quality preset')
@click.option('--no-preprocess', is_flag=True, help='Skip preprocessing')
@click.option('--no-comparison', is_flag=True, help='Skip creating comparison images')
def colorize(input_path, output_dir, method, quality, no_preprocess, no_comparison):
    """Colorize a single image or directory of images."""
    config = load_config()
    components = initialize_components(config)

    input_path = Path(input_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    click.echo(f"\n🎨 Hybrid Photo Colorization System")
    click.echo(f"{'='*60}")
    click.echo(f"Method: {method}")
    click.echo(f"Quality: {quality}")

    if input_path.is_file():
        # Single file
        click.echo(f"\n Processing single image: {input_path.name}")

        if method != 'local' and not components['claude_analyzer']:
            click.echo("⚠️  Claude Vision not available, using local-only mode")
            method = 'local'

        result = components['batch_processor']._process_single_image(
            image_path=input_path,
            output_dir=output_dir,
            method=method,
            preprocess=not no_preprocess,
            create_comparison=not no_comparison
        )

        if result.success:
            click.echo(f"\n✓ Success! Colorized image saved to: {result.output_path}")
            click.echo(f"  Cost: ${result.cost:.4f}")
        else:
            click.echo(f"\n✗ Failed: {result.error}")

    elif input_path.is_dir():
        # Directory
        click.echo(f"\nProcessing directory: {input_path}")

        results = components['batch_processor'].process_directory(
            input_dir=input_path,
            output_dir=output_dir,
            method=method
        )

        click.echo(f"\n✓ Processed {len(results)} images")
    else:
        click.echo(f"✗ Error: {input_path} is not a valid file or directory")


@cli.command()
@click.option('--input', '-i', 'input_path', required=True, type=click.Path(exists=True),
              help='Input image file')
@click.option('--output', '-o', 'output_file', type=click.Path(),
              help='Output JSON file (default: print to console)')
def analyze(input_path, output_file):
    """Analyze a photo with Claude Vision (analysis only, no colorization)."""
    config = load_config()
    components = initialize_components(config)

    if not components['claude_analyzer']:
        click.echo("✗ Error: Claude Vision API key not configured")
        return

    input_path = Path(input_path)

    click.echo(f"\n🔍 Analyzing: {input_path.name}")

    try:
        analysis = components['claude_analyzer'].analyze_photo(input_path)

        click.echo(f"\n{'='*60}")
        click.echo("ANALYSIS RESULTS")
        click.echo(f"{'='*60}\n")
        click.echo(analysis['raw_analysis'])
        click.echo(f"\n{'='*60}")
        click.echo(f"Tokens used: {analysis['tokens_used']['input']} input, "
                  f"{analysis['tokens_used']['output']} output")

        # Calculate cost
        cost = (analysis['tokens_used']['input'] / 1_000_000) * 3.00
        cost += (analysis['tokens_used']['output'] / 1_000_000) * 15.00
        click.echo(f"Estimated cost: ${cost:.4f}")

        # Save to file if requested
        if output_file:
            import json
            with open(output_file, 'w') as f:
                json.dump(analysis, f, indent=2)
            click.echo(f"\n✓ Analysis saved to: {output_file}")

    except Exception as e:
        click.echo(f"\n✗ Error: {e}")


@cli.command()
@click.option('--input', '-i', 'input_dir', required=True, type=click.Path(exists=True),
              help='Input directory')
@click.option('--output', '-o', 'output_dir', type=click.Path(), default='./output',
              help='Output directory')
@click.option('--method', '-m', type=click.Choice(['local', 'hybrid', 'premium']),
              default='hybrid', help='Processing method')
@click.option('--max-cost', type=float, help='Maximum cost for batch (USD)')
@click.option('--recursive', '-r', is_flag=True, help='Process subdirectories')
def batch(input_dir, output_dir, method, max_cost, recursive):
    """Process multiple images in batch mode."""
    config = load_config()
    components = initialize_components(config)

    input_dir = Path(input_dir)
    output_dir = Path(output_dir)

    click.echo(f"\n📦 Batch Processing")
    click.echo(f"{'='*60}")

    # Estimate cost first
    import glob
    image_count = len(list(input_dir.glob('*.[jJ][pP][gG]'))) + \
                  len(list(input_dir.glob('*.[pP][nN][gG]')))

    if method != 'local':
        estimate = components['batch_processor'].estimate_batch_cost(image_count, method)
        click.echo(f"\nEstimated cost: ${estimate['estimated_cost']:.2f}")
        click.echo(f"Cost per image: ${estimate['cost_per_image']:.4f}")

        if max_cost and estimate['estimated_cost'] > max_cost:
            click.echo(f"\n⚠️  Warning: Estimated cost exceeds limit (${max_cost:.2f})")
            if not click.confirm("Continue anyway?"):
                return

    # Process
    results = components['batch_processor'].process_directory(
        input_dir=input_dir,
        output_dir=output_dir,
        method=method,
        max_cost=max_cost,
        recursive=recursive
    )

    click.echo(f"\n✓ Batch processing complete!")


@cli.command()
@click.option('--period', type=click.Choice(['day', 'week', 'month', 'all']),
              default='month', help='Time period for stats')
def stats(period):
    """Show cost statistics and budget status."""
    config = load_config()
    cost_tracker = CostTracker(
        daily_budget=config['cost_management']['daily_budget'],
        monthly_budget=config['cost_management']['monthly_budget']
    )

    click.echo(cost_tracker.generate_report(period=period, format='text'))


@cli.command()
@click.option('--client', '-c', required=True, help='Client name')
@click.option('--base-dir', type=click.Path(), default='./projects',
              help='Base directory for projects')
def create_project(client, base_dir):
    """Create a new client project structure."""
    config = load_config()
    business = BusinessFeatures(
        watermark_text=config['business'].get('watermark_text')
    )

    dirs = business.create_client_project(client, Path(base_dir))

    click.echo(f"\n✓ Project created for: {client}")
    click.echo(f"\nDirectory structure:")
    for name, path in dirs.items():
        click.echo(f"  {name:12s}: {path}")


@cli.command()
@click.option('--input', '-i', 'input_path', required=True, type=click.Path(exists=True),
              help='Input image')
@click.option('--output', '-o', 'output_path', required=True, type=click.Path(),
              help='Output image')
@click.option('--position', type=click.Choice(['bottom_right', 'bottom_left', 'center']),
              default='bottom_right', help='Watermark position')
def watermark(input_path, output_path, position):
    """Add watermark to an image."""
    config = load_config()
    business = BusinessFeatures(
        watermark_text=config['business'].get('watermark_text')
    )

    result = business.add_watermark(
        image_path=Path(input_path),
        output_path=Path(output_path),
        position=position
    )

    click.echo(f"✓ Watermarked image saved to: {result}")


@cli.command()
def setup():
    """Interactive setup wizard."""
    click.echo("\n🎨 Hybrid Photo Colorization System - Setup")
    click.echo("="*60)

    # Check for API key
    api_key = os.getenv('ANTHROPIC_API_KEY')
    if api_key:
        click.echo("✓ ANTHROPIC_API_KEY found")
    else:
        click.echo("✗ ANTHROPIC_API_KEY not set")
        if click.confirm("Would you like to set it now?"):
            api_key = click.prompt("Enter your Anthropic API key", hide_input=True)
            env_file = Path(".env")
            with open(env_file, 'a') as f:
                f.write(f"\nANTHROPIC_API_KEY={api_key}\n")
            click.echo("✓ API key saved to .env")

    # Test GPU availability
    import torch
    if torch.cuda.is_available():
        click.echo(f"✓ GPU available: {torch.cuda.get_device_name(0)}")
    else:
        click.echo("ℹ  No GPU detected - will use CPU (slower)")

    # Create directories
    for dir_name in ['input', 'output', 'cache', 'models']:
        Path(dir_name).mkdir(exist_ok=True)
    click.echo("✓ Directories created")

    click.echo("\n✓ Setup complete!")
    click.echo("\nNext steps:")
    click.echo("  1. Place B&W photos in ./input/")
    click.echo("  2. Run: python src/colorizer.py colorize -i ./input/ -o ./output/")
    click.echo("  3. Check results in ./output/")


if __name__ == '__main__':
    cli()
