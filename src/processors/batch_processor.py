"""
Batch processing system for handling multiple images efficiently.
Coordinates preprocessing, analysis, and colorization.
"""

from pathlib import Path
from typing import List, Optional, Dict, Callable
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
import json


@dataclass
class ProcessingResult:
    """Result of processing a single image."""
    input_path: Path
    output_path: Optional[Path]
    success: bool
    error: Optional[str] = None
    metadata: Optional[Dict] = None
    cost: float = 0.0


class BatchProcessor:
    """
    Handles batch processing of multiple images with progress tracking
    and cost management.
    """

    def __init__(
        self,
        preprocessor,
        claude_analyzer,
        local_colorizer,
        cost_tracker,
        cache_manager,
        max_workers: int = 4
    ):
        """
        Initialize batch processor.

        Args:
            preprocessor: ImagePreprocessor instance
            claude_analyzer: ClaudeVisionAnalyzer instance
            local_colorizer: LocalDeOldifyColorizer instance
            cost_tracker: CostTracker instance
            cache_manager: CacheManager instance
            max_workers: Maximum parallel workers
        """
        self.preprocessor = preprocessor
        self.claude_analyzer = claude_analyzer
        self.local_colorizer = local_colorizer
        self.cost_tracker = cost_tracker
        self.cache_manager = cache_manager
        self.max_workers = max_workers

    def process_batch(
        self,
        image_paths: List[Path],
        output_dir: Path,
        method: str = "hybrid",
        max_cost: Optional[float] = None,
        preprocess: bool = True,
        create_comparisons: bool = True,
        export_metadata: bool = True
    ) -> List[ProcessingResult]:
        """
        Process a batch of images.

        Args:
            image_paths: List of input image paths
            output_dir: Output directory
            method: Processing method ('local', 'hybrid', 'premium')
            max_cost: Maximum cost for batch processing
            preprocess: Whether to preprocess images
            create_comparisons: Whether to create before/after comparisons
            export_metadata: Whether to export processing metadata

        Returns:
            List of ProcessingResult objects
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        results = []
        total_cost = 0.0

        # Validate images
        valid_images = self._validate_images(image_paths)
        print(f"\nProcessing {len(valid_images)} images with method: {method}")

        # Process with progress bar
        with tqdm(total=len(valid_images), desc="Processing images") as pbar:
            for image_path in valid_images:
                # Check cost limit
                if max_cost and total_cost >= max_cost:
                    print(f"\n⚠️  Stopping: Budget limit ${max_cost:.2f} reached")
                    remaining = len(valid_images) - len(results)
                    for remaining_path in valid_images[len(results):]:
                        results.append(ProcessingResult(
                            input_path=remaining_path,
                            output_path=None,
                            success=False,
                            error="Budget limit exceeded"
                        ))
                    break

                # Check daily budget
                if self.cost_tracker.is_budget_exceeded("daily"):
                    print(f"\n🚫 Daily budget exceeded! Switching to local-only mode")
                    method = "local"

                # Process single image
                result = self._process_single_image(
                    image_path=image_path,
                    output_dir=output_dir,
                    method=method,
                    preprocess=preprocess,
                    create_comparison=create_comparisons
                )

                results.append(result)
                total_cost += result.cost

                # Update progress
                pbar.update(1)
                pbar.set_postfix({
                    'success': sum(1 for r in results if r.success),
                    'cost': f'${total_cost:.2f}'
                })

        # Export metadata if requested
        if export_metadata:
            self._export_metadata(results, output_dir)

        # Print summary
        self._print_summary(results, total_cost)

        return results

    def _process_single_image(
        self,
        image_path: Path,
        output_dir: Path,
        method: str,
        preprocess: bool,
        create_comparison: bool
    ) -> ProcessingResult:
        """Process a single image."""
        cost = 0.0
        metadata = {}

        try:
            working_path = image_path

            # Preprocess if requested
            if preprocess:
                working_path = self.preprocessor.preprocess(
                    image_path=image_path,
                    output_path=output_dir / f"{image_path.stem}_preprocessed.jpg"
                )
                metadata['preprocessed'] = True

            # Analyze with Claude Vision if using hybrid or premium method
            claude_analysis = None
            if method in ["hybrid", "premium"]:
                try:
                    claude_analysis = self.claude_analyzer.analyze_photo(
                        image_path=working_path,
                        use_cache=True
                    )
                    # Extract cost from analysis
                    if 'tokens_used' in claude_analysis:
                        tokens_in = claude_analysis['tokens_used']['input']
                        tokens_out = claude_analysis['tokens_used']['output']
                        cost += (tokens_in / 1_000_000) * 3.00
                        cost += (tokens_out / 1_000_000) * 15.00
                    metadata['claude_analysis'] = claude_analysis.get('parsed_data', {})
                except Exception as e:
                    print(f"⚠️  Claude analysis failed: {e}, falling back to local-only")
                    method = "local"

            # Colorize
            output_path = output_dir / f"{image_path.stem}_colorized.jpg"

            if method == "local" or claude_analysis is None:
                # Local-only colorization
                colorized_path = self.local_colorizer.colorize(
                    image_path=working_path,
                    output_path=output_path
                )
            else:
                # Hybrid colorization with Claude insights
                colorized_path = self.local_colorizer.colorize_with_hints(
                    image_path=working_path,
                    claude_analysis=claude_analysis,
                    output_path=output_path
                )

            metadata['colorization_method'] = method
            metadata['cost'] = cost

            # Create comparison if requested
            if create_comparison:
                comparison_path = output_dir / f"{image_path.stem}_comparison.jpg"
                self.preprocessor.create_comparison(
                    original_path=image_path,
                    colorized_path=colorized_path,
                    output_path=comparison_path
                )
                metadata['comparison_path'] = str(comparison_path)

            return ProcessingResult(
                input_path=image_path,
                output_path=colorized_path,
                success=True,
                metadata=metadata,
                cost=cost
            )

        except Exception as e:
            return ProcessingResult(
                input_path=image_path,
                output_path=None,
                success=False,
                error=str(e),
                cost=cost
            )

    def _validate_images(self, image_paths: List[Path]) -> List[Path]:
        """Validate and filter image paths."""
        valid_paths = []
        supported_formats = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}

        for path in image_paths:
            if not path.exists():
                print(f"⚠️  Skipping: {path} (not found)")
                continue

            if path.suffix.lower() not in supported_formats:
                print(f"⚠️  Skipping: {path} (unsupported format)")
                continue

            valid_paths.append(path)

        return valid_paths

    def _export_metadata(self, results: List[ProcessingResult], output_dir: Path):
        """Export processing metadata to JSON."""
        metadata_file = output_dir / "batch_metadata.json"

        metadata = {
            'total_processed': len(results),
            'successful': sum(1 for r in results if r.success),
            'failed': sum(1 for r in results if not r.success),
            'total_cost': sum(r.cost for r in results),
            'results': [
                {
                    'input': str(r.input_path),
                    'output': str(r.output_path) if r.output_path else None,
                    'success': r.success,
                    'error': r.error,
                    'cost': r.cost,
                    'metadata': r.metadata
                }
                for r in results
            ]
        }

        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)

        print(f"\n📄 Metadata exported to: {metadata_file}")

    def _print_summary(self, results: List[ProcessingResult], total_cost: float):
        """Print processing summary."""
        successful = sum(1 for r in results if r.success)
        failed = sum(1 for r in results if not r.success)

        print(f"\n{'='*60}")
        print(f"BATCH PROCESSING SUMMARY")
        print(f"{'='*60}")
        print(f"Total images:     {len(results)}")
        print(f"Successful:       {successful} ✓")
        print(f"Failed:           {failed} ✗")
        print(f"Total cost:       ${total_cost:.2f}")
        print(f"Average cost:     ${total_cost/len(results):.3f} per image" if results else "N/A")
        print(f"{'='*60}\n")

        # Show budget status
        budget_status = self.cost_tracker.get_budget_status()
        print(f"Budget Status:")
        print(f"  Daily:   ${budget_status['daily']['spent']:.2f} / "
              f"${budget_status['daily']['budget']:.2f} "
              f"({budget_status['daily']['percentage']:.1f}%)")
        print(f"  Monthly: ${budget_status['monthly']['spent']:.2f} / "
              f"${budget_status['monthly']['budget']:.2f} "
              f"({budget_status['monthly']['percentage']:.1f}%)")

    def estimate_batch_cost(
        self,
        num_images: int,
        method: str = "hybrid"
    ) -> Dict:
        """
        Estimate cost for batch processing.

        Args:
            num_images: Number of images
            method: Processing method

        Returns:
            Cost estimate dictionary
        """
        estimate = {
            'num_images': num_images,
            'method': method,
            'estimated_cost': 0.0,
            'cost_per_image': 0.0
        }

        if method == "local":
            estimate['estimated_cost'] = 0.0
            estimate['cost_per_image'] = 0.0
        elif method in ["hybrid", "premium"]:
            # Estimate based on average Claude Vision cost
            # ~1500 input tokens + 500 output tokens per image
            cost_per_image = (1500 / 1_000_000) * 3.00 + (500 / 1_000_000) * 15.00
            estimate['estimated_cost'] = cost_per_image * num_images
            estimate['cost_per_image'] = cost_per_image

        return estimate

    def process_directory(
        self,
        input_dir: Path,
        output_dir: Path,
        method: str = "hybrid",
        max_cost: Optional[float] = None,
        recursive: bool = False
    ) -> List[ProcessingResult]:
        """
        Process all images in a directory.

        Args:
            input_dir: Input directory
            output_dir: Output directory
            method: Processing method
            max_cost: Maximum cost
            recursive: Whether to process subdirectories

        Returns:
            List of processing results
        """
        # Find all images
        image_extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.tiff', '*.tif']
        image_paths = []

        for ext in image_extensions:
            if recursive:
                image_paths.extend(input_dir.rglob(ext))
                image_paths.extend(input_dir.rglob(ext.upper()))
            else:
                image_paths.extend(input_dir.glob(ext))
                image_paths.extend(input_dir.glob(ext.upper()))

        # Remove duplicates
        image_paths = list(set(image_paths))

        if not image_paths:
            print(f"No images found in {input_dir}")
            return []

        print(f"Found {len(image_paths)} images in {input_dir}")

        # Process batch
        return self.process_batch(
            image_paths=image_paths,
            output_dir=output_dir,
            method=method,
            max_cost=max_cost
        )
