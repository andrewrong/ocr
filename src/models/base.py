"""Base OCR adapter interface.

This module defines the abstract base class for all OCR adapters.
"""

from abc import ABC, abstractmethod
from typing import Any

from PIL import Image


class OCRAdapter(ABC):
    """Abstract base class for OCR adapters.

    All OCR backend implementations must inherit from this class
    and implement the required methods.

    Attributes:
        name: Identifier for the adapter class.
    """

    name: str = ""

    @abstractmethod
    async def recognize(self, image: Image.Image, **kwargs: Any) -> dict[str, Any]:
        """Recognize text in the given image.

        Args:
            image: PIL Image object to process.
            **kwargs: Additional arguments (prompt, language, etc.).
                - prompt: Custom prompt for the model
                - language: Language hint

        Returns:
            Dictionary containing:
                - text: Recognized text content
                - confidence: Confidence score (0-1) or None
                - raw_response: Raw API response for debugging

        Raises:
            ConnectionError: If cannot connect to backend service.
            HTTPStatusError: If backend returns error response.
        """
        pass

    @abstractmethod
    async def health_check(self) -> dict[str, Any]:
        """Check the health status of the backend.

        Returns:
            Dictionary containing:
                - status: "ok" or "error"
                - model: Model name
                - loaded: Whether model is loaded
                - error: Error message if status is "error"
        """
        pass
