"""Tests for model router.

This module tests the ModelRouter which manages OCR model selection.
"""

from unittest.mock import AsyncMock

import pytest
from PIL import Image

from src.core.router import ModelRouter
from src.utils.config import (
    BackendsConfig,
    Config,
    LMStudioConfig,
    OllamaConfig,
    PaddleConfig,
    RouterConfig,
    ServiceConfig,
    TesseractConfig,
)


class TestModelRouterInit:
    """Tests for ModelRouter initialization."""

    @pytest.fixture
    def config_with_ollama(self) -> Config:
        """Create configuration with Ollama enabled."""
        return Config(
            service=ServiceConfig(),
            router=RouterConfig(default_strategy="ollama"),
            backends=BackendsConfig(
                lmstudio=LMStudioConfig(enabled=False),
                ollama=OllamaConfig(
                    enabled=True,
                    host="localhost",
                    port=11434,
                    model="glm-ocr",
                ),
                paddle=PaddleConfig(enabled=False),
                tesseract=TesseractConfig(enabled=False),
            ),
        )

    def test_init_loads_enabled_adapters(self, config_with_ollama: Config) -> None:
        """Test that router loads enabled adapters on init."""
        router = ModelRouter(config_with_ollama)

        assert "ollama" in router.adapters
        assert router.adapters["ollama"].name == "ollama"

    def test_init_maps_strategy_aliases(self, config_with_ollama: Config) -> None:
        """Test that strategy aliases are mapped correctly."""
        router = ModelRouter(config_with_ollama)

        # "accurate" should map to "ollama" since it's the only accurate model
        assert "accurate" in router.adapters
        assert router.adapters["accurate"] is router.adapters["ollama"]

    def test_init_no_enabled_backends(self) -> None:
        """Test initialization when no backends are enabled."""
        config = Config(
            service=ServiceConfig(),
            router=RouterConfig(default_strategy="ollama"),
            backends=BackendsConfig(
                lmstudio=LMStudioConfig(enabled=False),
                ollama=OllamaConfig(enabled=False),
                paddle=PaddleConfig(enabled=False),
                tesseract=TesseractConfig(enabled=False),
            ),
        )

        router = ModelRouter(config)

        assert len(router.adapters) == 0


class TestModelRouterRoute:
    """Tests for ModelRouter.route() method."""

    @pytest.fixture
    def config_with_ollama(self) -> Config:
        """Create configuration with Ollama enabled."""
        return Config(
            service=ServiceConfig(),
            router=RouterConfig(default_strategy="ollama"),
            backends=BackendsConfig(
                lmstudio=LMStudioConfig(enabled=False),
                ollama=OllamaConfig(
                    enabled=True,
                    host="localhost",
                    port=11434,
                    model="glm-ocr",
                ),
                paddle=PaddleConfig(enabled=False),
                tesseract=TesseractConfig(enabled=False),
            ),
        )

    @pytest.fixture
    def router(self, config_with_ollama: Config) -> ModelRouter:
        """Create router instance."""
        return ModelRouter(config_with_ollama)

    @pytest.fixture
    def mock_image(self) -> Image.Image:
        """Create a real PIL Image for testing."""
        return Image.new("RGB", (100, 100), color="white")

    async def test_route_with_explicit_strategy(
        self,
        router: ModelRouter,
        mock_image: Image.Image,
    ) -> None:
        """Test routing with explicitly specified strategy."""
        # Mock the adapter's recognize method
        mock_adapter = AsyncMock()
        mock_adapter.name = "ollama"
        mock_adapter.recognize.return_value = {
            "text": "Test result",
            "confidence": None,
            "raw_response": {},
        }
        router.adapters["ollama"] = mock_adapter

        result = await router.route(mock_image, strategy="ollama")

        assert result.text == "Test result"
        assert result.model == "ollama"
        mock_adapter.recognize.assert_called_once()

    async def test_route_with_auto_strategy_uses_default(
        self,
        router: ModelRouter,
        mock_image: Image.Image,
    ) -> None:
        """Test that auto strategy uses configured default."""
        mock_adapter = AsyncMock()
        mock_adapter.name = "ollama"
        mock_adapter.recognize.return_value = {
            "text": "Auto result",
            "confidence": None,
            "raw_response": {},
        }
        router.adapters["ollama"] = mock_adapter

        result = await router.route(mock_image, strategy="auto")

        assert result.text == "Auto result"

    async def test_route_with_unknown_strategy_raises(
        self,
        router: ModelRouter,
        mock_image: Image.Image,
    ) -> None:
        """Test that unknown strategy raises error."""
        with pytest.raises(ValueError) as exc_info:
            await router.route(mock_image, strategy="unknown")

        assert "Unknown strategy" in str(exc_info.value)

    async def test_route_passes_kwargs_to_adapter(
        self,
        router: ModelRouter,
        mock_image: Image.Image,
    ) -> None:
        """Test that extra kwargs are passed to adapter."""
        mock_adapter = AsyncMock()
        mock_adapter.name = "ollama"
        mock_adapter.recognize.return_value = {
            "text": "Result",
            "confidence": None,
            "raw_response": {},
        }
        router.adapters["ollama"] = mock_adapter

        await router.route(
            mock_image,
            strategy="ollama",
            prompt="Custom prompt",
            language="chi_sim",
        )

        call_kwargs = mock_adapter.recognize.call_args[1]
        assert call_kwargs["prompt"] == "Custom prompt"
        assert call_kwargs["language"] == "chi_sim"

    async def test_route_includes_processing_time(
        self,
        router: ModelRouter,
        mock_image: Image.Image,
    ) -> None:
        """Test that result includes processing time."""
        mock_adapter = AsyncMock()
        mock_adapter.name = "ollama"
        mock_adapter.recognize.return_value = {
            "text": "Result",
            "confidence": None,
            "raw_response": {},
        }
        router.adapters["ollama"] = mock_adapter

        result = await router.route(mock_image, strategy="ollama")

        assert result.processing_time >= 0.0


class TestModelRouterSelectAdapter:
    """Tests for _select_adapter internal method."""

    @pytest.fixture
    def config_with_ollama(self) -> Config:
        """Create configuration with Ollama enabled."""
        return Config(
            service=ServiceConfig(),
            router=RouterConfig(default_strategy="ollama"),
            backends=BackendsConfig(
                lmstudio=LMStudioConfig(enabled=False),
                ollama=OllamaConfig(
                    enabled=True,
                    host="localhost",
                    port=11434,
                    model="glm-ocr",
                ),
                paddle=PaddleConfig(enabled=False),
                tesseract=TesseractConfig(enabled=False),
            ),
        )

    def test_select_adapter_explicit(self, config_with_ollama: Config) -> None:
        """Test explicit strategy selection."""
        router = ModelRouter(config_with_ollama)

        adapter_name = router._select_adapter("ollama", Image.new("RGB", (100, 100)))

        assert adapter_name == "ollama"

    def test_select_adapter_auto_uses_default(self, config_with_ollama: Config) -> None:
        """Test auto selection uses default from config."""
        router = ModelRouter(config_with_ollama)

        adapter_name = router._select_adapter("auto", Image.new("RGB", (100, 100)))

        assert adapter_name == "ollama"


class TestModelRouterHealth:
    """Tests for health check aggregation."""

    @pytest.fixture
    def config_with_ollama(self) -> Config:
        """Create configuration with Ollama enabled."""
        return Config(
            service=ServiceConfig(),
            router=RouterConfig(default_strategy="ollama"),
            backends=BackendsConfig(
                lmstudio=LMStudioConfig(enabled=False),
                ollama=OllamaConfig(
                    enabled=True,
                    host="localhost",
                    port=11434,
                    model="glm-ocr",
                ),
                paddle=PaddleConfig(enabled=False),
                tesseract=TesseractConfig(enabled=False),
            ),
        )

    async def test_health_check_aggregates_adapter_status(
        self,
        config_with_ollama: Config,
    ) -> None:
        """Test that health check returns status of all adapters."""
        router = ModelRouter(config_with_ollama)

        # Mock adapter health check
        mock_adapter = AsyncMock()
        mock_adapter.health_check.return_value = {
            "status": "ok",
            "model": "glm-ocr",
            "loaded": True,
        }
        router.adapters["ollama"] = mock_adapter

        result = await router.health_check()

        assert "ollama" in result
        assert result["ollama"]["status"] == "ok"
