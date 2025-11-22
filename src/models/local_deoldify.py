"""
Local DeOldify model integration for cost-free base colorization.
Provides the foundation for hybrid colorization approach.
"""

import os
from pathlib import Path
from typing import Optional, Dict, Tuple
import torch
from PIL import Image
import warnings

warnings.filterwarnings("ignore")


class LocalDeOldifyColorizer:
    """
    Wrapper for DeOldify model to perform local colorization without API costs.
    """

    def __init__(
        self,
        model_dir: Path = Path("./models"),
        use_gpu: bool = True,
        render_factor: int = 35
    ):
        """
        Initialize DeOldify colorizer.

        Args:
            model_dir: Directory to store model weights
            use_gpu: Whether to use GPU acceleration if available
            render_factor: Quality factor (10-40+, higher = better quality but slower)
        """
        self.model_dir = model_dir
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self.render_factor = render_factor
        self.device = self._setup_device(use_gpu)
        self.colorizer = None
        self._model_loaded = False

    def _setup_device(self, use_gpu: bool) -> torch.device:
        """Setup compute device (GPU or CPU)."""
        if use_gpu and torch.cuda.is_available():
            device = torch.device("cuda")
            print(f"Using GPU: {torch.cuda.get_device_name(0)}")
        else:
            device = torch.device("cpu")
            print("Using CPU for colorization")
        return device

    def load_model(self, model_type: str = "artistic") -> None:
        """
        Load DeOldify model.

        Args:
            model_type: 'artistic' or 'stable' (artistic is more vibrant)
        """
        if self._model_loaded:
            return

        try:
            # Import DeOldify components
            from deoldify import device
            from deoldify.device_id import DeviceId
            from deoldify.visualize import get_image_colorizer

            # Set device
            if self.device.type == "cuda":
                device.set(device=DeviceId.GPU0)
            else:
                device.set(device=DeviceId.CPU)

            # Load colorizer
            self.colorizer = get_image_colorizer(
                artistic=(model_type == "artistic"),
                render_factor=self.render_factor
            )
            self._model_loaded = True
            print(f"DeOldify model loaded successfully ({model_type} mode)")

        except ImportError:
            raise ImportError(
                "DeOldify not installed. Install with: pip install deoldify"
            )
        except Exception as e:
            raise Exception(f"Failed to load DeOldify model: {str(e)}")

    def colorize(
        self,
        image_path: Path,
        output_path: Optional[Path] = None,
        render_factor: Optional[int] = None,
        watermarked: bool = True
    ) -> Path:
        """
        Colorize a single image using DeOldify.

        Args:
            image_path: Path to input grayscale image
            output_path: Optional output path (auto-generated if None)
            render_factor: Override default render factor
            watermarked: Whether to include DeOldify watermark

        Returns:
            Path to colorized image
        """
        if not self._model_loaded:
            self.load_model()

        # Set render factor
        rf = render_factor or self.render_factor

        try:
            # Generate output path if not provided
            if output_path is None:
                output_path = Path("./output") / f"{image_path.stem}_colorized.jpg"
                output_path.parent.mkdir(parents=True, exist_ok=True)

            # Colorize using DeOldify
            result_path = self.colorizer.plot_transformed_image(
                path=str(image_path),
                render_factor=rf,
                watermarked=watermarked,
                figsize=(20, 20)
            )

            # DeOldify saves to results folder by default, move to desired location
            # The actual implementation depends on DeOldify version
            # For now, we'll use the get_transformed_image method instead
            colorized_image = self.colorizer.get_transformed_image(
                path=str(image_path),
                render_factor=rf,
                watermarked=watermarked
            )

            # Save the result
            colorized_image.save(output_path, quality=95)

            return output_path

        except Exception as e:
            raise Exception(f"Colorization failed: {str(e)}")

    def colorize_with_hints(
        self,
        image_path: Path,
        color_hints: Optional[Dict] = None,
        claude_analysis: Optional[Dict] = None,
        output_path: Optional[Path] = None
    ) -> Path:
        """
        Colorize image with optional color hints from Claude Vision analysis.

        This is a basic implementation. Advanced version could use color hints
        to guide the colorization process through post-processing.

        Args:
            image_path: Path to input image
            color_hints: Manual color hints (not used in base DeOldify)
            claude_analysis: Claude Vision analysis results
            output_path: Optional output path

        Returns:
            Path to colorized image
        """
        # Base DeOldify doesn't support color hints directly
        # But we can use Claude analysis to adjust render factor
        render_factor = self.render_factor

        if claude_analysis:
            # Adjust quality based on Claude's confidence
            confidence = claude_analysis.get("parsed_data", {}).get("confidence", "medium")
            if confidence == "high":
                render_factor = min(40, render_factor + 5)  # Higher quality
            elif confidence == "low":
                render_factor = max(20, render_factor - 5)  # Standard quality

        return self.colorize(
            image_path=image_path,
            output_path=output_path,
            render_factor=render_factor
        )

    def batch_colorize(
        self,
        image_paths: list[Path],
        output_dir: Path,
        progress_callback=None
    ) -> Dict[str, Path]:
        """
        Colorize multiple images in batch.

        Args:
            image_paths: List of input image paths
            output_dir: Output directory for colorized images
            progress_callback: Optional callback for progress updates

        Returns:
            Dictionary mapping input paths to output paths
        """
        if not self._model_loaded:
            self.load_model()

        output_dir.mkdir(parents=True, exist_ok=True)
        results = {}

        for idx, image_path in enumerate(image_paths):
            try:
                output_path = output_dir / f"{image_path.stem}_colorized.jpg"
                result_path = self.colorize(image_path, output_path)
                results[str(image_path)] = result_path

                if progress_callback:
                    progress_callback(idx + 1, len(image_paths))

            except Exception as e:
                print(f"Error colorizing {image_path}: {str(e)}")
                results[str(image_path)] = None

        return results

    def get_model_info(self) -> Dict:
        """Get information about the loaded model."""
        return {
            "loaded": self._model_loaded,
            "device": str(self.device),
            "render_factor": self.render_factor,
            "model_dir": str(self.model_dir),
            "gpu_available": torch.cuda.is_available()
        }

    def set_render_factor(self, render_factor: int) -> None:
        """
        Update render factor for quality control.

        Args:
            render_factor: Quality factor (10-40+)
        """
        if render_factor < 10:
            print("Warning: render_factor < 10 may produce poor results")
        elif render_factor > 45:
            print("Warning: render_factor > 45 may be very slow")

        self.render_factor = render_factor


class SimpleColorizer:
    """
    Fallback simple colorizer when DeOldify is not available.
    Uses basic image processing to add subtle color tones.
    """

    def __init__(self):
        """Initialize simple colorizer."""
        pass

    def colorize(
        self,
        image_path: Path,
        output_path: Path,
        tint_color: Tuple[int, int, int] = (245, 222, 179)  # Sepia tone
    ) -> Path:
        """
        Apply simple sepia-like colorization as fallback.

        Args:
            image_path: Input image path
            output_path: Output image path
            tint_color: RGB tint color to apply

        Returns:
            Path to output image
        """
        with Image.open(image_path) as img:
            # Convert to RGB if needed
            if img.mode != 'RGB':
                img = img.convert('RGB')

            # Convert to grayscale first
            grayscale = img.convert('L')

            # Apply sepia tint
            sepia = Image.new('RGB', grayscale.size)
            pixels = sepia.load()
            gray_pixels = grayscale.load()

            for y in range(sepia.size[1]):
                for x in range(sepia.size[0]):
                    gray_val = gray_pixels[x, y]
                    # Apply tint proportionally
                    r = min(255, int(gray_val * tint_color[0] / 255))
                    g = min(255, int(gray_val * tint_color[1] / 255))
                    b = min(255, int(gray_val * tint_color[2] / 255))
                    pixels[x, y] = (r, g, b)

            # Save result
            sepia.save(output_path, quality=95)

        return output_path
