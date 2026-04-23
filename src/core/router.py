"""Model router for OCR backends.

This module provides intelligent routing between different OCR backends
based on configuration and image characteristics.
"""

import logging
import time
from typing import Any

from PIL import Image

from src.api.schemas import ImageInfo, OCRResultData
from src.models.base import OCRAdapter
from src.models.lmstudio import LMStudioAdapter
from src.models.ollama import OllamaAdapter
from src.utils.config import Config

logger = logging.getLogger(__name__)


class ModelRouter:
    """Routes OCR requests to appropriate backend adapters.

    The router manages multiple OCR backends and selects the most
    appropriate one based on strategy and image characteristics.

    Attributes:
        config: Application configuration.
        adapters: Dictionary of loaded adapter instances.

    Example:
        >>> config = Config()
        >>> router = ModelRouter(config)
        >>> result = await router.route(image, strategy="auto")
    """

    def __init__(self, config: Config) -> None:
        """Initialize the model router.

        Args:
            config: Application configuration containing backend settings.
        """
        self.config = config
        self.adapters: dict[str, OCRAdapter] = {}
        self._load_adapters()

        logger.info(
            "ModelRouter initialized",
            extra={
                "loaded_adapters": list(self.adapters.keys()),
                "default_strategy": config.router.default_strategy,
            },
        )

    def _load_adapters(self) -> None:
        """Load enabled adapters based on configuration.

        This method instantiates adapters for all enabled backends
        and creates strategy aliases (fast, accurate, etc.).
        """
        backends = self.config.backends

        # Load LM Studio if enabled
        if backends.lmstudio.enabled:
            lmstudio_adapter = LMStudioAdapter(
                host=backends.lmstudio.host,
                port=backends.lmstudio.port,
                model=backends.lmstudio.model,
                timeout=backends.lmstudio.timeout,
            )
            self.adapters["lmstudio"] = lmstudio_adapter

            logger.debug(
                "Loaded LM Studio adapter",
                extra={
                    "host": backends.lmstudio.host,
                    "port": backends.lmstudio.port,
                    "model": backends.lmstudio.model,
                },
            )

        # Load Ollama if enabled
        if backends.ollama.enabled:
            ollama_adapter = OllamaAdapter(
                host=backends.ollama.host,
                port=backends.ollama.port,
                model=backends.ollama.model,
                timeout=backends.ollama.timeout,
            )
            self.adapters["ollama"] = ollama_adapter

            logger.debug(
                "Loaded Ollama adapter",
                extra={
                    "host": backends.ollama.host,
                    "port": backends.ollama.port,
                    "model": backends.ollama.model,
                },
            )

        # Map "accurate" strategy to first available accurate backend
        # Prefer LM Studio, then Ollama
        for accurate_backend in ["lmstudio", "ollama"]:
            if accurate_backend in self.adapters:
                self.adapters["accurate"] = self.adapters[accurate_backend]
                break

        # Future: Load PaddleOCR if enabled
        if backends.paddle.enabled:
            # TODO: Implement PaddleOCR adapter
            logger.warning("PaddleOCR adapter not yet implemented")

        # Future: Load Tesseract if enabled
        if backends.tesseract.enabled:
            # TODO: Implement Tesseract adapter
            logger.warning("Tesseract adapter not yet implemented")

    async def route(
        self,
        image: Image.Image,
        strategy: str = "auto",
        **kwargs: Any,
    ) -> OCRResultData:
        """Route OCR request to appropriate adapter.

        Args:
            image: PIL Image to process.
            strategy: Routing strategy (auto, fast, accurate, or adapter name).
            **kwargs: Additional arguments passed to adapter.

        Returns:
            OCR result data including text, model info, and processing time.

        Raises:
            ValueError: If strategy is unknown or no adapters available.
            ConnectionError: If cannot connect to backend service.
        """
        # Select appropriate adapter
        adapter_name = self._select_adapter(strategy, image)
        adapter = self.adapters.get(adapter_name)

        if not adapter:
            raise ValueError(
                f"Unknown strategy: {strategy}. Available: {list(self.adapters.keys())}"
            )

        logger.debug(
            "Routing OCR request",
            extra={"strategy": strategy, "adapter": adapter_name},
        )

        # Execute recognition with timing
        start_time = time.time()
        result = await adapter.recognize(image, **kwargs)
        processing_time = time.time() - start_time

        # Build image info
        width, height = image.size
        img_format = image.format or "Unknown"
        image_info = ImageInfo(width=width, height=height, format=img_format)

        # Build result
        return OCRResultData(
            text=result["text"],
            format=kwargs.get("format", "text"),
            model=adapter.name,
            confidence=result.get("confidence"),
            processing_time=processing_time,
            image_info=image_info,
        )

    def _select_adapter(self, strategy: str, image: Image.Image) -> str:
        """Select adapter based on strategy and image characteristics.

        Args:
            strategy: Routing strategy.
            image: Image to be processed.

        Returns:
            Name of the selected adapter.
        """
        # Explicit strategy selection
        if strategy != "auto":
            return strategy

        # TODO: Implement intelligent routing based on image characteristics
        # For now, use configured default
        default = self.config.router.default_strategy

        # If default is "auto", fallback to first available adapter
        if default == "auto" and self.adapters:
            # Prefer accurate/lmstudio/ollama if available
            for preferred in ["accurate", "lmstudio", "ollama"]:
                if preferred in self.adapters:
                    return preferred
            return next(iter(self.adapters.keys()))

        return default

    async def health_check(self) -> dict[str, Any]:
        """Check health status of all adapters.

        Returns:
            Dictionary mapping adapter names to their health status.
        """
        results = {}

        for name, adapter in self.adapters.items():
            try:
                results[name] = await adapter.health_check()
            except Exception as e:
                logger.warning(
                    f"Health check failed for {name}",
                    extra={"error": str(e)},
                )
                results[name] = {
                    "status": "error",
                    "error": str(e),
                }

        return results
