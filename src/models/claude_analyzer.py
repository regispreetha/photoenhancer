"""
Claude Vision API integration for intelligent photo analysis and color recommendations.
Provides historical context, object identification, and color palette suggestions.
"""

import base64
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import anthropic
from PIL import Image
import io


class ClaudeVisionAnalyzer:
    """
    Analyzes black and white photos using Claude Vision API to provide
    intelligent color recommendations and historical context.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "claude-3-5-sonnet-20241022",
        max_tokens: int = 1024,
        cache_manager=None,
        cost_tracker=None
    ):
        """
        Initialize Claude Vision analyzer.

        Args:
            api_key: Anthropic API key
            model: Claude model to use
            max_tokens: Maximum tokens for response
            cache_manager: Optional cache manager for storing results
            cost_tracker: Optional cost tracker for monitoring API usage
        """
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens
        self.cache_manager = cache_manager
        self.cost_tracker = cost_tracker

    def encode_image(self, image_path: Path, max_size: int = 1568) -> Tuple[str, str]:
        """
        Encode image to base64 and resize if needed to optimize API costs.

        Args:
            image_path: Path to image file
            max_size: Maximum dimension (Claude Vision optimal size)

        Returns:
            Tuple of (base64_data, media_type)
        """
        with Image.open(image_path) as img:
            # Convert to RGB if needed
            if img.mode != 'RGB':
                img = img.convert('RGB')

            # Resize if too large to optimize costs
            if max(img.size) > max_size:
                ratio = max_size / max(img.size)
                new_size = tuple(int(dim * ratio) for dim in img.size)
                img = img.resize(new_size, Image.Resampling.LANCZOS)

            # Convert to JPEG and encode
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=85)
            image_data = base64.standard_b64encode(buffer.getvalue()).decode("utf-8")

        return image_data, "image/jpeg"

    def analyze_photo(
        self,
        image_path: Path,
        custom_prompt: Optional[str] = None,
        use_cache: bool = True
    ) -> Dict:
        """
        Analyze a black and white photo for colorization insights.

        Args:
            image_path: Path to the image file
            custom_prompt: Optional custom analysis prompt
            use_cache: Whether to use cached results if available

        Returns:
            Dictionary containing analysis results and color recommendations
        """
        # Check cache first
        cache_key = f"claude_analysis_{image_path.stem}_{image_path.stat().st_mtime}"
        if use_cache and self.cache_manager:
            cached_result = self.cache_manager.get(cache_key)
            if cached_result:
                return cached_result

        # Encode image
        image_data, media_type = self.encode_image(image_path)

        # Build analysis prompt
        if custom_prompt:
            prompt = custom_prompt
        else:
            prompt = self._build_default_prompt()

        try:
            # Call Claude Vision API
            message = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": media_type,
                                    "data": image_data,
                                },
                            },
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ],
                    }
                ],
            )

            # Parse response
            analysis_text = message.content[0].text

            # Track costs
            if self.cost_tracker:
                input_tokens = message.usage.input_tokens
                output_tokens = message.usage.output_tokens
                cost = self._calculate_cost(input_tokens, output_tokens)
                self.cost_tracker.record_api_call(
                    service="claude_vision",
                    cost=cost,
                    tokens_input=input_tokens,
                    tokens_output=output_tokens
                )

            # Structure the analysis
            result = {
                "raw_analysis": analysis_text,
                "parsed_data": self._parse_analysis(analysis_text),
                "tokens_used": {
                    "input": message.usage.input_tokens,
                    "output": message.usage.output_tokens
                },
                "model": self.model,
                "image_path": str(image_path)
            }

            # Cache the result
            if use_cache and self.cache_manager:
                self.cache_manager.set(cache_key, result)

            return result

        except Exception as e:
            raise Exception(f"Claude Vision API error: {str(e)}")

    def _build_default_prompt(self) -> str:
        """Build the default analysis prompt."""
        return """Analyze this black and white photograph for accurate colorization.

Please provide a detailed analysis in the following format:

**HISTORICAL PERIOD:**
Identify the likely decade/era based on visible clues (clothing styles, architecture, vehicles, technology).

**SETTING:**
- Location type (indoor/outdoor, urban/rural)
- Season (if determinable)
- Lighting conditions (natural/artificial, time of day)

**KEY OBJECTS & RECOMMENDED COLORS:**
List major elements with specific color recommendations. For each, consider historical accuracy:
- People: skin tones, hair color, clothing colors
- Vehicles: typical colors for the era
- Buildings/Architecture: common materials and paint colors of the period
- Natural elements: sky, grass, trees, water
- Furniture/Decor: period-appropriate colors

**COLOR PALETTE (RGB values):**
Provide specific RGB values for:
1. Primary subject colors (3-5 colors)
2. Background/environment colors (2-3 colors)
3. Skin tone recommendations (if people present)

**SPECIAL CONSIDERATIONS:**
- Any faded or damaged areas
- High-confidence color identifications (e.g., stop signs, flags)
- Atmospheric conditions (fog, dust, weather)
- Cultural/regional context that affects color choices

**CONFIDENCE LEVEL:**
Rate your confidence in the color recommendations (High/Medium/Low) and explain why.

Please be specific and focus on actionable color guidance for the colorization process."""

    def _parse_analysis(self, analysis_text: str) -> Dict:
        """
        Parse the Claude Vision response into structured data.

        Args:
            analysis_text: Raw analysis text from Claude

        Returns:
            Structured dictionary with parsed data
        """
        parsed = {
            "historical_period": "",
            "setting": {},
            "color_recommendations": [],
            "rgb_palette": [],
            "special_notes": [],
            "confidence": "medium"
        }

        # Simple parsing - extract key sections
        # In production, this could be more sophisticated with regex or JSON mode
        lines = analysis_text.split('\n')
        current_section = None

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Identify sections
            if "HISTORICAL PERIOD" in line.upper():
                current_section = "period"
            elif "SETTING" in line.upper():
                current_section = "setting"
            elif "KEY OBJECTS" in line.upper() or "RECOMMENDED COLORS" in line.upper():
                current_section = "objects"
            elif "COLOR PALETTE" in line.upper() or "RGB" in line.upper():
                current_section = "palette"
            elif "SPECIAL CONSIDERATIONS" in line.upper():
                current_section = "special"
            elif "CONFIDENCE" in line.upper():
                current_section = "confidence"
            elif current_section == "period" and not line.startswith('**'):
                parsed["historical_period"] += line + " "
            elif current_section == "objects" and not line.startswith('**'):
                if line.startswith('-'):
                    parsed["color_recommendations"].append(line[1:].strip())
            elif current_section == "palette" and any(char.isdigit() for char in line):
                # Try to extract RGB values
                parsed["rgb_palette"].append(line)
            elif current_section == "special" and not line.startswith('**'):
                if line.startswith('-'):
                    parsed["special_notes"].append(line[1:].strip())
            elif current_section == "confidence" and not line.startswith('**'):
                if "high" in line.lower():
                    parsed["confidence"] = "high"
                elif "low" in line.lower():
                    parsed["confidence"] = "low"

        return parsed

    def _calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """
        Calculate API call cost based on token usage.

        Pricing for Claude 3.5 Sonnet (as of 2024):
        - Input: $3 per million tokens
        - Output: $15 per million tokens

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Cost in USD
        """
        input_cost = (input_tokens / 1_000_000) * 3.00
        output_cost = (output_tokens / 1_000_000) * 15.00
        return input_cost + output_cost

    def batch_analyze(
        self,
        image_paths: List[Path],
        max_cost: Optional[float] = None,
        progress_callback=None
    ) -> Dict[str, Dict]:
        """
        Analyze multiple images in batch with cost control.

        Args:
            image_paths: List of image paths to analyze
            max_cost: Maximum total cost for batch (optional)
            progress_callback: Optional callback for progress updates

        Returns:
            Dictionary mapping image paths to analysis results
        """
        results = {}
        total_cost = 0.0

        for idx, image_path in enumerate(image_paths):
            # Check cost limit
            if max_cost and total_cost >= max_cost:
                print(f"Stopping batch analysis: budget limit ${max_cost:.2f} reached")
                break

            try:
                result = self.analyze_photo(image_path)
                results[str(image_path)] = result

                # Update cost tracking
                if self.cost_tracker:
                    total_cost = self.cost_tracker.get_total_cost()

                # Progress callback
                if progress_callback:
                    progress_callback(idx + 1, len(image_paths), total_cost)

            except Exception as e:
                results[str(image_path)] = {"error": str(e)}

        return results

    def suggest_color_palette(self, analysis: Dict) -> List[Tuple[int, int, int]]:
        """
        Extract suggested RGB color palette from analysis.

        Args:
            analysis: Analysis result dictionary

        Returns:
            List of RGB tuples
        """
        palette = []
        rgb_strings = analysis.get("parsed_data", {}).get("rgb_palette", [])

        for rgb_str in rgb_strings:
            # Try to extract RGB values (e.g., "RGB(120, 80, 60)" or "120, 80, 60")
            import re
            matches = re.findall(r'\d+', rgb_str)
            if len(matches) >= 3:
                r, g, b = int(matches[0]), int(matches[1]), int(matches[2])
                # Validate RGB range
                if all(0 <= val <= 255 for val in [r, g, b]):
                    palette.append((r, g, b))

        return palette
