"""
Image preprocessing and optimization utilities.
Prepares images for efficient colorization and API usage.
"""

from pathlib import Path
from typing import Tuple, Optional
from PIL import Image, ImageEnhance, ImageFilter
import cv2
import numpy as np


class ImagePreprocessor:
    """
    Preprocesses images for optimal colorization results and cost efficiency.
    """

    def __init__(self, max_size: int = 2048, jpeg_quality: int = 95):
        """
        Initialize preprocessor.

        Args:
            max_size: Maximum dimension for resized images
            jpeg_quality: JPEG quality for saved images (1-100)
        """
        self.max_size = max_size
        self.jpeg_quality = jpeg_quality

    def preprocess(
        self,
        image_path: Path,
        output_path: Optional[Path] = None,
        enhance: bool = True,
        denoise: bool = True,
        resize: bool = True
    ) -> Path:
        """
        Preprocess an image for colorization.

        Args:
            image_path: Input image path
            output_path: Optional output path
            enhance: Whether to enhance contrast/sharpness
            denoise: Whether to apply denoising
            resize: Whether to resize to max_size

        Returns:
            Path to preprocessed image
        """
        # Load image
        img = Image.open(image_path)

        # Convert to RGB if needed
        if img.mode != 'RGB':
            img = img.convert('RGB')

        # Resize if needed
        if resize and max(img.size) > self.max_size:
            img = self._resize_image(img, self.max_size)

        # Denoise
        if denoise:
            img = self._denoise_image(img)

        # Enhance
        if enhance:
            img = self._enhance_image(img)

        # Generate output path if not provided
        if output_path is None:
            output_path = image_path.parent / f"{image_path.stem}_preprocessed.jpg"

        # Save
        img.save(output_path, quality=self.jpeg_quality, optimize=True)

        return output_path

    def _resize_image(self, img: Image.Image, max_size: int) -> Image.Image:
        """
        Resize image maintaining aspect ratio.

        Args:
            img: PIL Image
            max_size: Maximum dimension

        Returns:
            Resized image
        """
        ratio = max_size / max(img.size)
        new_size = tuple(int(dim * ratio) for dim in img.size)
        return img.resize(new_size, Image.Resampling.LANCZOS)

    def _denoise_image(self, img: Image.Image, strength: int = 7) -> Image.Image:
        """
        Apply denoising to reduce artifacts.

        Args:
            img: PIL Image
            strength: Denoising strength (higher = more smoothing)

        Returns:
            Denoised image
        """
        # Convert to numpy array for OpenCV processing
        img_array = np.array(img)

        # Apply Non-local Means Denoising
        denoised = cv2.fastNlMeansDenoisingColored(
            img_array,
            None,
            h=strength,
            hColor=strength,
            templateWindowSize=7,
            searchWindowSize=21
        )

        return Image.fromarray(denoised)

    def _enhance_image(
        self,
        img: Image.Image,
        contrast: float = 1.1,
        sharpness: float = 1.2,
        brightness: float = 1.0
    ) -> Image.Image:
        """
        Enhance image quality.

        Args:
            img: PIL Image
            contrast: Contrast enhancement factor (1.0 = no change)
            sharpness: Sharpness enhancement factor
            brightness: Brightness adjustment factor

        Returns:
            Enhanced image
        """
        # Enhance contrast
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(contrast)

        # Enhance sharpness
        enhancer = ImageEnhance.Sharpness(img)
        img = enhancer.enhance(sharpness)

        # Adjust brightness if needed
        if brightness != 1.0:
            enhancer = ImageEnhance.Brightness(img)
            img = enhancer.enhance(brightness)

        return img

    def create_comparison(
        self,
        original_path: Path,
        colorized_path: Path,
        output_path: Path,
        orientation: str = "horizontal"
    ) -> Path:
        """
        Create side-by-side comparison image.

        Args:
            original_path: Path to original B&W image
            colorized_path: Path to colorized image
            output_path: Output path for comparison
            orientation: 'horizontal' or 'vertical'

        Returns:
            Path to comparison image
        """
        original = Image.open(original_path)
        colorized = Image.open(colorized_path)

        # Ensure same size
        if original.size != colorized.size:
            colorized = colorized.resize(original.size, Image.Resampling.LANCZOS)

        # Create comparison
        if orientation == "horizontal":
            comparison = Image.new('RGB', (original.width * 2, original.height))
            comparison.paste(original, (0, 0))
            comparison.paste(colorized, (original.width, 0))
        else:  # vertical
            comparison = Image.new('RGB', (original.width, original.height * 2))
            comparison.paste(original, (0, 0))
            comparison.paste(colorized, (0, original.height))

        comparison.save(output_path, quality=self.jpeg_quality)
        return output_path

    def optimize_for_api(self, image_path: Path, max_size: int = 1568) -> Path:
        """
        Optimize image specifically for Claude Vision API to minimize costs.

        Args:
            image_path: Input image path
            max_size: Maximum dimension (Claude optimal size)

        Returns:
            Path to optimized image
        """
        img = Image.open(image_path)

        # Convert to RGB
        if img.mode != 'RGB':
            img = img.convert('RGB')

        # Resize to Claude's optimal size (1568px max dimension)
        if max(img.size) > max_size:
            img = self._resize_image(img, max_size)

        # Save with moderate compression
        output_path = image_path.parent / f"{image_path.stem}_api_optimized.jpg"
        img.save(output_path, quality=85, optimize=True)

        return output_path

    def assess_quality(self, image_path: Path) -> dict:
        """
        Assess image quality and characteristics.

        Args:
            image_path: Path to image

        Returns:
            Dictionary with quality metrics
        """
        img = Image.open(image_path)
        img_array = np.array(img)

        # Calculate sharpness (Laplacian variance)
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()

        # Calculate noise level (estimate)
        noise = self._estimate_noise(gray)

        # Calculate brightness
        brightness = np.mean(gray)

        # Calculate contrast
        contrast = np.std(gray)

        return {
            'size': img.size,
            'mode': img.mode,
            'sharpness': float(sharpness),
            'noise_level': float(noise),
            'brightness': float(brightness),
            'contrast': float(contrast),
            'file_size_mb': image_path.stat().st_size / (1024 * 1024),
            'needs_enhancement': sharpness < 100 or noise > 10
        }

    def _estimate_noise(self, gray_image: np.ndarray) -> float:
        """
        Estimate noise level in grayscale image.

        Args:
            gray_image: Grayscale image array

        Returns:
            Noise level estimate
        """
        # Use median absolute deviation method
        H, W = gray_image.shape
        M = [[1, -2, 1],
             [-2, 4, -2],
             [1, -2, 1]]

        sigma = np.sum(np.sum(np.absolute(cv2.filter2D(gray_image, -1, np.array(M)))))
        sigma = sigma * np.sqrt(0.5 * np.pi) / (6 * (W - 2) * (H - 2))

        return sigma

    def batch_preprocess(
        self,
        image_paths: list[Path],
        output_dir: Path,
        progress_callback=None
    ) -> list[Path]:
        """
        Preprocess multiple images.

        Args:
            image_paths: List of input image paths
            output_dir: Output directory
            progress_callback: Optional progress callback

        Returns:
            List of preprocessed image paths
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        results = []

        for idx, image_path in enumerate(image_paths):
            try:
                output_path = output_dir / f"{image_path.stem}_preprocessed.jpg"
                result = self.preprocess(image_path, output_path)
                results.append(result)

                if progress_callback:
                    progress_callback(idx + 1, len(image_paths))

            except Exception as e:
                print(f"Error preprocessing {image_path}: {e}")
                results.append(None)

        return results
