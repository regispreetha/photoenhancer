"""
Business integration features including watermarking, reporting, and client management.
Tailored for professional use at Blooming Tree Financials.
"""

from pathlib import Path
from typing import Optional, List, Dict
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime
import csv
import json


class BusinessFeatures:
    """
    Business-oriented features for professional photo colorization services.
    """

    def __init__(
        self,
        business_name: str = "Blooming Tree Financials",
        watermark_text: Optional[str] = None,
        watermark_opacity: float = 0.3
    ):
        """
        Initialize business features.

        Args:
            business_name: Name of the business
            watermark_text: Custom watermark text
            watermark_opacity: Watermark opacity (0.0-1.0)
        """
        self.business_name = business_name
        self.watermark_text = watermark_text or f"© {business_name}"
        self.watermark_opacity = watermark_opacity

    def add_watermark(
        self,
        image_path: Path,
        output_path: Path,
        position: str = "bottom_right",
        text: Optional[str] = None
    ) -> Path:
        """
        Add watermark to image.

        Args:
            image_path: Input image path
            output_path: Output image path
            position: Watermark position ('bottom_right', 'bottom_left', 'center')
            text: Custom watermark text (uses default if None)

        Returns:
            Path to watermarked image
        """
        # Load image
        img = Image.open(image_path).convert("RGBA")

        # Create watermark layer
        watermark = Image.new("RGBA", img.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(watermark)

        # Use custom text or default
        watermark_text = text or self.watermark_text

        # Try to use a nice font, fall back to default if not available
        try:
            font_size = max(20, int(img.height * 0.03))
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", font_size)
        except Exception:
            font = ImageFont.load_default()

        # Get text bounding box
        bbox = draw.textbbox((0, 0), watermark_text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        # Calculate position
        margin = 20
        if position == "bottom_right":
            x = img.width - text_width - margin
            y = img.height - text_height - margin
        elif position == "bottom_left":
            x = margin
            y = img.height - text_height - margin
        elif position == "center":
            x = (img.width - text_width) // 2
            y = (img.height - text_height) // 2
        else:
            x = img.width - text_width - margin
            y = img.height - text_height - margin

        # Draw text with semi-transparency
        alpha = int(255 * self.watermark_opacity)
        draw.text((x, y), watermark_text, fill=(255, 255, 255, alpha), font=font)

        # Composite watermark onto image
        watermarked = Image.alpha_composite(img, watermark)

        # Convert back to RGB and save
        watermarked_rgb = watermarked.convert("RGB")
        watermarked_rgb.save(output_path, quality=95)

        return output_path

    def create_client_project(
        self,
        client_name: str,
        base_dir: Path = Path("./projects")
    ) -> Dict[str, Path]:
        """
        Create directory structure for a client project.

        Args:
            client_name: Name of the client
            base_dir: Base directory for projects

        Returns:
            Dictionary of created directories
        """
        # Sanitize client name for directory
        safe_name = "".join(c for c in client_name if c.isalnum() or c in (' ', '_', '-'))
        safe_name = safe_name.replace(' ', '_')

        project_dir = base_dir / safe_name
        dirs = {
            'project': project_dir,
            'input': project_dir / 'input',
            'output': project_dir / 'output',
            'previews': project_dir / 'previews',
            'final': project_dir / 'final',
            'metadata': project_dir / 'metadata'
        }

        # Create all directories
        for dir_path in dirs.values():
            dir_path.mkdir(parents=True, exist_ok=True)

        # Create project info file
        info = {
            'client_name': client_name,
            'created': datetime.now().isoformat(),
            'business': self.business_name,
            'directories': {k: str(v) for k, v in dirs.items()}
        }

        with open(dirs['metadata'] / 'project_info.json', 'w') as f:
            json.dump(info, f, indent=2)

        print(f"✓ Created project structure for client: {client_name}")
        return dirs

    def generate_invoice_report(
        self,
        processing_results: List,
        client_name: str,
        output_path: Path,
        price_per_image: float = 5.0
    ) -> Path:
        """
        Generate invoice report for client billing.

        Args:
            processing_results: List of ProcessingResult objects
            client_name: Client name
            output_path: Output path for invoice
            price_per_image: Price per successfully processed image

        Returns:
            Path to invoice file
        """
        successful = [r for r in processing_results if r.success]
        total_images = len(successful)
        total_amount = total_images * price_per_image

        # Create invoice content
        invoice = f"""
{'='*70}
INVOICE - {self.business_name}
{'='*70}

Client: {client_name}
Date: {datetime.now().strftime('%Y-%m-%d')}
Invoice #: INV-{datetime.now().strftime('%Y%m%d-%H%M%S')}

{'='*70}
SERVICE DETAILS
{'='*70}

Photo Colorization Service
  - Images processed: {total_images}
  - Rate per image:   ${price_per_image:.2f}

{'='*70}
AMOUNT DUE
{'='*70}

Subtotal:           ${total_amount:.2f}

TOTAL:              ${total_amount:.2f}

{'='*70}

Images processed:
"""

        for idx, result in enumerate(successful, 1):
            invoice += f"\n  {idx}. {result.input_path.name}"

        invoice += f"""

{'='*70}
Thank you for your business!
{self.business_name}
{'='*70}
"""

        # Save invoice
        with open(output_path, 'w') as f:
            f.write(invoice)

        print(f"✓ Invoice generated: {output_path}")
        return output_path

    def export_cost_report_csv(
        self,
        processing_results: List,
        output_path: Path
    ) -> Path:
        """
        Export detailed cost report as CSV for accounting.

        Args:
            processing_results: List of ProcessingResult objects
            output_path: Output CSV path

        Returns:
            Path to CSV file
        """
        with open(output_path, 'w', newline='') as f:
            writer = csv.writer(f)

            # Header
            writer.writerow([
                'Image Name',
                'Processing Method',
                'Success',
                'API Cost',
                'Timestamp'
            ])

            # Data rows
            for result in processing_results:
                method = result.metadata.get('colorization_method', 'unknown') if result.metadata else 'unknown'
                writer.writerow([
                    result.input_path.name,
                    method,
                    'Yes' if result.success else 'No',
                    f"${result.cost:.4f}",
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                ])

            # Summary row
            total_cost = sum(r.cost for r in processing_results)
            successful = sum(1 for r in processing_results if r.success)
            writer.writerow([])
            writer.writerow(['SUMMARY', '', '', '', ''])
            writer.writerow(['Total Images', len(processing_results), '', '', ''])
            writer.writerow(['Successful', successful, '', '', ''])
            writer.writerow(['Total API Cost', '', '', f"${total_cost:.4f}", ''])

        print(f"✓ Cost report exported: {output_path}")
        return output_path

    def create_preview_package(
        self,
        image_paths: List[Path],
        output_dir: Path,
        client_name: str,
        add_watermarks: bool = True
    ) -> Path:
        """
        Create a preview package for client review with watermarked images.

        Args:
            image_paths: List of colorized image paths
            output_dir: Output directory for previews
            client_name: Client name
            add_watermarks: Whether to add watermarks to previews

        Returns:
            Path to preview directory
        """
        preview_dir = output_dir / f"{client_name}_previews"
        preview_dir.mkdir(parents=True, exist_ok=True)

        for image_path in image_paths:
            if add_watermarks:
                output_path = preview_dir / f"preview_{image_path.name}"
                self.add_watermark(
                    image_path=image_path,
                    output_path=output_path,
                    position="bottom_right"
                )
            else:
                # Just copy the image
                import shutil
                shutil.copy2(image_path, preview_dir / image_path.name)

        # Create readme
        readme_path = preview_dir / "README.txt"
        with open(readme_path, 'w') as f:
            f.write(f"""
Preview Package for {client_name}
Generated by {self.business_name}
Date: {datetime.now().strftime('%Y-%m-%d')}

This package contains {len(image_paths)} preview images.
{'Watermarks will be removed in final delivery.' if add_watermarks else ''}

Please review and provide feedback.
            """)

        print(f"✓ Preview package created: {preview_dir}")
        return preview_dir

    def batch_watermark(
        self,
        image_paths: List[Path],
        output_dir: Path,
        position: str = "bottom_right"
    ) -> List[Path]:
        """
        Add watermarks to multiple images.

        Args:
            image_paths: List of image paths
            output_dir: Output directory
            position: Watermark position

        Returns:
            List of watermarked image paths
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        watermarked_paths = []

        for image_path in image_paths:
            output_path = output_dir / f"watermarked_{image_path.name}"
            try:
                self.add_watermark(
                    image_path=image_path,
                    output_path=output_path,
                    position=position
                )
                watermarked_paths.append(output_path)
            except Exception as e:
                print(f"⚠️  Failed to watermark {image_path.name}: {e}")

        return watermarked_paths
