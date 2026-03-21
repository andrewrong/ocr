"""Tests for API schemas.

This module tests the Pydantic models for API request/response validation.
"""

import pytest
from pydantic import ValidationError

from src.api.schemas import ImageInfo, OCRRequest, OCRResponse, OCRResultData


class TestOCRRequest:
    """Tests for OCRRequest model."""

    def test_valid_request_with_defaults(self) -> None:
        """Test creating request with default values."""
        request = OCRRequest()

        assert request.strategy == "auto"
        assert request.prompt == "Text Recognition:"
        assert request.format == "text"
        assert request.language == "auto"

    def test_valid_request_with_custom_values(self) -> None:
        """Test creating request with custom values."""
        request = OCRRequest(
            strategy="ollama",
            prompt="Formula Recognition:",
            format="markdown",
            language="chi_sim",
        )

        assert request.strategy == "ollama"
        assert request.prompt == "Formula Recognition:"
        assert request.format == "markdown"
        assert request.language == "chi_sim"

    def test_invalid_strategy(self) -> None:
        """Test that invalid strategy raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            OCRRequest(strategy="invalid_strategy")

        assert "strategy" in str(exc_info.value)

    def test_invalid_format(self) -> None:
        """Test that invalid format raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            OCRRequest(format="invalid_format")

        assert "format" in str(exc_info.value)


class TestImageInfo:
    """Tests for ImageInfo model."""

    def test_valid_image_info(self) -> None:
        """Test creating valid image info."""
        info = ImageInfo(width=1920, height=1080, format="PNG")

        assert info.width == 1920
        assert info.height == 1080
        assert info.format == "PNG"

    def test_image_info_validation(self) -> None:
        """Test image info validation constraints."""
        with pytest.raises(ValidationError):
            ImageInfo(width=-1, height=1080, format="PNG")

        with pytest.raises(ValidationError):
            ImageInfo(width=1920, height=0, format="PNG")


class TestOCRResultData:
    """Tests for OCRResultData model."""

    def test_valid_result_data(self) -> None:
        """Test creating valid result data."""
        image_info = ImageInfo(width=800, height=600, format="JPEG")
        data = OCRResultData(
            text="Hello World",
            format="text",
            model="glm-ocr",
            processing_time=1.23,
            image_info=image_info,
        )

        assert data.text == "Hello World"
        assert data.format == "text"
        assert data.model == "glm-ocr"
        assert data.processing_time == 1.23
        assert data.image_info == image_info
        assert data.confidence is None

    def test_optional_confidence(self) -> None:
        """Test that confidence is optional."""
        data = OCRResultData(
            text="Test",
            format="text",
            model="test-model",
            processing_time=0.5,
            image_info=ImageInfo(width=100, height=100, format="PNG"),
            confidence=0.95,
        )

        assert data.confidence == 0.95


class TestOCRResponse:
    """Tests for OCRResponse model."""

    def test_success_response(self) -> None:
        """Test creating successful response."""
        result_data = OCRResultData(
            text="Recognized text",
            format="text",
            model="glm-ocr",
            processing_time=1.5,
            image_info=ImageInfo(width=1024, height=768, format="PNG"),
        )
        response = OCRResponse(success=True, data=result_data)

        assert response.success is True
        assert response.data.text == "Recognized text"
        assert response.error is None

    def test_error_response(self) -> None:
        """Test creating error response."""
        response = OCRResponse(
            success=False,
            data=None,
            error="Model not available",
        )

        assert response.success is False
        assert response.data is None
        assert response.error == "Model not available"

    def test_response_validation(self) -> None:
        """Test response validation rules."""
        # Success response must have data
        with pytest.raises(ValidationError):
            OCRResponse(success=True, data=None)

        # Error response should have error message
        with pytest.raises(ValidationError):
            OCRResponse(success=False, data=None, error=None)
