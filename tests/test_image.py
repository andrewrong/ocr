"""Tests for image optimization utilities.

This module tests the image compression and optimization functionality.
"""

from io import BytesIO

import pytest
from PIL import Image

from src.utils.image import get_image_info, optimize_image


class TestOptimizeImage:
    """Tests for optimize_image function."""

    def create_test_image(
        self,
        width: int = 1000,
        height: int = 1000,
        mode: str = "RGB",
        format: str = "PNG",
    ) -> bytes:
        """Create a test image and return as bytes."""
        img = Image.new(mode, (width, height), color="white")
        buffer = BytesIO()
        img.save(buffer, format=format)
        return buffer.getvalue()

    def test_small_image_skipped(self) -> None:
        """Test that small images are not compressed."""
        # Create a small image (< 2MB default threshold)
        image_bytes = self.create_test_image(1000, 1000)
        original_size = len(image_bytes)

        optimized_bytes, meta = optimize_image(image_bytes)

        # Small image should not be processed
        assert not meta["was_resized"]
        assert not meta["was_recompressed"]
        assert meta["compression_ratio"] == 0.0
        assert len(optimized_bytes) == original_size

    def test_large_image_compressed(self) -> None:
        """Test that large images are compressed."""
        # Create a large image by using large dimensions with complex content
        img = Image.new("RGB", (4000, 3000), color="white")
        # Add content to increase file size
        from PIL import ImageDraw

        draw = ImageDraw.Draw(img)
        for i in range(0, 4000, 100):
            for j in range(0, 3000, 100):
                draw.rectangle([i, j, i + 50, j + 50], fill=(i % 255, j % 255, 100))

        buffer = BytesIO()
        img.save(buffer, format="PNG", compress_level=0)
        image_bytes = buffer.getvalue()

        # Skip if not large enough
        if len(image_bytes) < 2 * 1024 * 1024:
            pytest.skip("Test image not large enough")

        optimized_bytes, meta = optimize_image(image_bytes)

        # Should be compressed
        assert meta["compression_ratio"] > 0
        assert len(optimized_bytes) < len(image_bytes)
        assert "optimized_size_mb" in meta

    def test_custom_threshold(self) -> None:
        """Test custom size threshold."""
        # Create image that is small by default but large for custom threshold
        image_bytes = self.create_test_image(2000, 2000)

        # Use 100KB threshold
        optimized_bytes, meta = optimize_image(image_bytes, max_file_size=100 * 1024)

        # Should be processed with low threshold
        if len(image_bytes) > 100 * 1024:
            assert meta["was_resized"] or meta["was_recompressed"]

    def test_dimension_reduction(self) -> None:
        """Test that large dimensions are reduced."""
        # Create a large image that exceeds dimension limit
        img = Image.new("RGB", (5000, 4000), color="white")
        # Add content to make file > 2MB
        from PIL import ImageDraw

        draw = ImageDraw.Draw(img)
        for i in range(0, 5000, 50):
            for j in range(0, 4000, 50):
                draw.rectangle([i, j, i + 25, j + 25], fill=(i % 255, j % 255, 128))

        buffer = BytesIO()
        img.save(buffer, format="PNG")
        image_bytes = buffer.getvalue()

        if len(image_bytes) < 2 * 1024 * 1024:
            pytest.skip("Test image not large enough")

        optimized_bytes, meta = optimize_image(
            image_bytes, max_dimension=1920, max_file_size=2 * 1024 * 1024
        )

        # Check dimensions were reduced
        max_dimension = max(meta["optimized_dimensions"])
        assert max_dimension <= 1920
        assert meta["was_resized"]

    def test_rgba_conversion(self) -> None:
        """Test that RGBA images are converted to RGB."""
        # Create RGBA image
        img = Image.new("RGBA", (1000, 1000), color=(255, 255, 255, 128))

        buffer = BytesIO()
        img.save(buffer, format="PNG")
        image_bytes = buffer.getvalue()

        # Use low threshold to force processing
        optimized_bytes, meta = optimize_image(image_bytes, max_file_size=50 * 1024)

        # Should be processed
        if len(image_bytes) > 50 * 1024:
            # Check the optimized image is valid
            result_img = Image.open(BytesIO(optimized_bytes))
            assert result_img.mode == "RGB"


class TestGetImageInfo:
    """Tests for get_image_info function."""

    def test_valid_image(self) -> None:
        """Test getting info from valid image."""
        img = Image.new("RGB", (1920, 1080), color="white")
        buffer = BytesIO()
        img.save(buffer, format="PNG")

        info = get_image_info(buffer.getvalue())

        assert info["format"] == "PNG"
        assert info["mode"] == "RGB"
        assert info["width"] == 1920
        assert info["height"] == 1080
        assert info["dimensions"] == (1920, 1080)
        assert info["file_size"] == len(buffer.getvalue())
