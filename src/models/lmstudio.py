"""LM Studio OCR adapter.

This module provides an OCR adapter for LM Studio-hosted models,
using the OpenAI-compatible API.
"""

import base64
import io
import logging
import time
from typing import Any

import httpx
from PIL import Image

from src.models.base import OCRAdapter

logger = logging.getLogger(__name__)


class LMStudioAdapter(OCRAdapter):
    """Adapter for LM Studio OCR models.

    This adapter communicates with a local LM Studio instance via HTTP API
    to perform OCR on images. LM Studio uses an OpenAI-compatible API format.

    Attributes:
        name: Adapter identifier.
        base_url: Full URL of the LM Studio API.
        model: Name of the model to use.
        timeout: Request timeout in seconds.
        client: Async HTTP client.

    Example:
        >>> adapter = LMStudioAdapter(host="localhost", port=1234, model="glm-ocr")
        >>> result = await adapter.recognize(image)
        >>> print(result["text"])
    """

    name = "lmstudio"

    def __init__(
        self,
        host: str,
        port: int,
        model: str,
        timeout: int = 60,
    ) -> None:
        """Initialize the LM Studio adapter.

        Args:
            host: LM Studio server hostname.
            port: LM Studio server port.
            model: Model name to use for OCR.
            timeout: Request timeout in seconds.
        """
        self.base_url = f"http://{host}:{port}"
        self.model = model
        self.timeout = timeout
        self.client = httpx.AsyncClient(timeout=timeout)

        logger.debug(
            "Initialized LMStudioAdapter",
            extra={
                "base_url": self.base_url,
                "model": self.model,
                "timeout": self.timeout,
            },
        )

    async def recognize(
        self,
        image: Image.Image,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Recognize text in the image using LM Studio.

        Args:
            image: PIL Image to process.
            **kwargs: Additional options.
                - prompt: Custom prompt (default: "Text Recognition:")

        Returns:
            Dictionary with recognition results.
        """
        prompt = kwargs.get("prompt", "Text Recognition:")

        # Convert image to base64
        img_b64 = self._image_to_base64(image)

        # Build request payload (OpenAI vision-compatible format)
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{img_b64}"},
                    },
                ],
            }
        ]

        payload = {
            "model": self.model,
            "messages": messages,
        }

        logger.info(
            "Sending OCR request to LM Studio",
            extra={
                "model": self.model,
                "prompt": prompt,
                "image_size": image.size,
                "timeout": self.timeout,
            },
        )

        # Make API request and measure time
        api_start = time.time()
        response = await self.client.post(
            f"{self.base_url}/v1/chat/completions",
            json=payload,
        )
        api_time = time.time() - api_start
        response.raise_for_status()

        result = response.json()
        # OpenAI format: choices[0].message.content
        text = result.get("choices", [{}])[0].get("message", {}).get("content", "")

        logger.info(
            "Received OCR response from LM Studio",
            extra={
                "text_length": len(text),
                "api_call_time_sec": round(api_time, 2),
                "model": self.model,
            },
        )

        return {
            "text": text,
            "confidence": None,  # LM Studio doesn't return confidence
            "raw_response": result,
        }

    async def health_check(self) -> dict[str, Any]:
        """Check if LM Studio service and model are available.

        Returns:
            Health status dictionary.
        """
        try:
            response = await self.client.get(f"{self.base_url}/v1/models")
            response.raise_for_status()

            data = response.json()
            models = data.get("data", [])
            model_names = [m.get("id", "") for m in models]

            is_loaded = self.model in model_names

            return {
                "status": "ok",
                "model": self.model,
                "loaded": is_loaded,
                "available_models": model_names,
            }

        except httpx.ConnectError as e:
            logger.warning("Cannot connect to LM Studio service", extra={"error": str(e)})
            return {
                "status": "error",
                "model": self.model,
                "loaded": False,
                "error": f"Connection failed: {e!s}",
            }
        except httpx.HTTPStatusError as e:
            logger.warning(
                "LM Studio returned error",
                extra={"status_code": e.response.status_code},
            )
            return {
                "status": "error",
                "model": self.model,
                "loaded": False,
                "error": f"HTTP {e.response.status_code}",
            }

    def _image_to_base64(self, image: Image.Image) -> str:
        """Convert PIL Image to base64 string.

        Args:
            image: PIL Image object.

        Returns:
            Base64-encoded image string.
        """
        # Ensure image is in RGB format (PNG supports RGBA, but some models expect RGB)
        if image.mode in ("RGBA", "P"):
            image = image.convert("RGB")

        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        img_bytes = buffer.getvalue()

        return base64.b64encode(img_bytes).decode("utf-8")
