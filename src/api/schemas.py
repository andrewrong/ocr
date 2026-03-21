"""API request/response schemas.

This module defines the Pydantic models for API validation and serialization.
"""

from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator


class OCRRequest(BaseModel):
    """OCR request parameters.

    Attributes:
        strategy: Routing strategy for model selection.
        prompt: Custom prompt for the OCR model.
        format: Output format for recognized text.
        language: Language hint for the OCR model.
    """

    strategy: Literal["auto", "fast", "accurate", "ollama"] = Field(
        default="auto",
        description="Model selection strategy",
    )
    prompt: str = Field(
        default="Text Recognition:",
        description="Prompt for the OCR model",
    )
    format: Literal["text", "markdown", "json", "html"] = Field(
        default="text",
        description="Output format",
    )
    language: str = Field(
        default="auto",
        description="Language hint (e.g., 'chi_sim', 'eng')",
    )


class ImageInfo(BaseModel):
    """Image metadata.

    Attributes:
        width: Image width in pixels.
        height: Image height in pixels.
        format: Image format (PNG, JPEG, etc.).
    """

    width: int = Field(gt=0, description="Image width in pixels")
    height: int = Field(gt=0, description="Image height in pixels")
    format: str = Field(description="Image format (PNG, JPEG, etc.)")


class OptimizationInfo(BaseModel):
    """Image optimization metadata.

    Attributes:
        original_size_mb: Original file size in MB.
        optimized_size_mb: Optimized file size in MB.
        compression_ratio: Compression percentage saved.
        was_resized: Whether image dimensions were reduced.
    """

    original_size_mb: float = Field(description="Original file size in MB")
    optimized_size_mb: float = Field(description="Optimized file size in MB")
    compression_ratio: str = Field(description="Compression percentage saved")
    was_resized: bool = Field(description="Whether image was resized")


class OCRResultData(BaseModel):
    """OCR recognition result data.

    Attributes:
        text: Recognized text content.
        format: Output format of the text.
        model: Model used for recognition.
        confidence: Optional confidence score.
        processing_time: Time taken to process in seconds.
        image_info: Metadata about the processed image.
        optimization: Optional image optimization metadata.
    """

    text: str = Field(description="Recognized text content")
    format: str = Field(description="Output format")
    model: str = Field(description="Model used for recognition")
    confidence: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Optional confidence score",
    )
    processing_time: float = Field(
        ge=0.0,
        description="Processing time in seconds",
    )
    image_info: ImageInfo = Field(description="Image metadata")
    optimization: OptimizationInfo | None = Field(
        default=None,
        description="Image optimization info if compression was applied",
    )


class OCRResponse(BaseModel):
    """OCR API response.

    Attributes:
        success: Whether the request was successful.
        data: OCR result data (present if success=True).
        error: Error message (present if success=False).
    """

    success: bool = Field(description="Request success status")
    data: OCRResultData | None = Field(
        default=None,
        description="Result data if successful",
    )
    error: str | None = Field(
        default=None,
        description="Error message if failed",
    )

    @model_validator(mode="after")
    def validate_response(self) -> Self:
        """Validate that response has either data or error."""
        if self.success and self.data is None:
            raise ValueError("Successful response must include data")
        if not self.success and not self.error:
            raise ValueError("Failed response must include error message")
        return self
