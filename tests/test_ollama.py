"""Tests for Ollama adapter.

This module tests the Ollama OCR adapter with mocked HTTP responses.
"""

from unittest.mock import AsyncMock, patch

import pytest
import respx
from httpx import ConnectError, HTTPStatusError, Response

from src.models.ollama import OllamaAdapter


class TestOllamaAdapterInit:
    """Tests for OllamaAdapter initialization."""

    def test_init_with_default_timeout(self) -> None:
        """Test adapter initialization with default timeout."""
        adapter = OllamaAdapter(
            host="localhost",
            port=11434,
            model="glm-ocr",
        )

        assert adapter.base_url == "http://localhost:11434"
        assert adapter.model == "glm-ocr"
        assert adapter.timeout == 60

    def test_init_with_custom_timeout(self) -> None:
        """Test adapter initialization with custom timeout."""
        adapter = OllamaAdapter(
            host="127.0.0.1",
            port=8080,
            model="custom-model",
            timeout=120,
        )

        assert adapter.base_url == "http://127.0.0.1:8080"
        assert adapter.model == "custom-model"
        assert adapter.timeout == 120


class TestOllamaAdapterRecognize:
    """Tests for OllamaAdapter.recognize() method."""

    @pytest.fixture
    def adapter(self) -> OllamaAdapter:
        """Create adapter instance for tests."""
        return OllamaAdapter(
            host="localhost",
            port=11434,
            model="glm-ocr",
        )

    @pytest.fixture
    def sample_image(self) -> AsyncMock:
        """Create mock PIL Image."""
        mock_img = AsyncMock()
        mock_img.size = (800, 600)
        mock_img.format = "PNG"
        return mock_img

    @respx.mock
    async def test_recognize_success(self, adapter: OllamaAdapter, sample_image: AsyncMock) -> None:
        """Test successful text recognition."""
        # Mock the Ollama API response
        route = respx.post("http://localhost:11434/api/chat").mock(
            return_value=Response(
                200,
                json={
                    "message": {
                        "role": "assistant",
                        "content": "Hello World",
                    },
                    "done": True,
                },
            )
        )

        result = await adapter.recognize(sample_image, prompt="Text Recognition:")

        assert result["text"] == "Hello World"
        assert result["confidence"] is None
        assert "raw_response" in result
        assert route.called

        # Verify request payload
        request = route.calls[0].request
        import json

        payload = json.loads(request.content)
        assert payload["model"] == "glm-ocr"
        assert payload["stream"] is False
        assert len(payload["messages"]) == 1
        assert payload["messages"][0]["role"] == "user"

    @respx.mock
    async def test_recognize_with_custom_prompt(
        self,
        adapter: OllamaAdapter,
        sample_image: AsyncMock,
    ) -> None:
        """Test recognition with custom prompt."""
        route = respx.post("http://localhost:11434/api/chat").mock(
            return_value=Response(
                200,
                json={
                    "message": {"role": "assistant", "content": "Formula: E=mc²"},
                    "done": True,
                },
            )
        )

        result = await adapter.recognize(
            sample_image,
            prompt="Formula Recognition:",
        )

        assert result["text"] == "Formula: E=mc²"

        # Verify custom prompt was sent
        request = route.calls[0].request
        import json

        payload = json.loads(request.content)
        assert payload["messages"][0]["content"] == "Formula Recognition:"

    @respx.mock
    async def test_recognize_http_error(
        self,
        adapter: OllamaAdapter,
        sample_image: AsyncMock,
    ) -> None:
        """Test handling of HTTP error response."""
        respx.post("http://localhost:11434/api/chat").mock(
            return_value=Response(500, text="Internal Server Error")
        )

        with pytest.raises(HTTPStatusError):
            await adapter.recognize(sample_image)

    async def test_recognize_connection_error(
        self,
        adapter: OllamaAdapter,
        sample_image: AsyncMock,
    ) -> None:
        """Test handling of connection error."""
        # This test verifies that connection errors propagate correctly
        with (
            patch.object(
                adapter.client,
                "post",
                side_effect=ConnectError("Connection refused"),
            ),
            pytest.raises(ConnectError),
        ):
            await adapter.recognize(sample_image)


class TestOllamaAdapterHealthCheck:
    """Tests for OllamaAdapter.health_check() method."""

    @pytest.fixture
    def adapter(self) -> OllamaAdapter:
        """Create adapter instance for tests."""
        return OllamaAdapter(
            host="localhost",
            port=11434,
            model="glm-ocr",
        )

    @respx.mock
    async def test_health_check_success(self, adapter: OllamaAdapter) -> None:
        """Test successful health check."""
        # Mock the tags endpoint which lists available models
        respx.get("http://localhost:11434/api/tags").mock(
            return_value=Response(
                200,
                json={
                    "models": [
                        {"name": "glm-ocr", "modified_at": "2024-01-01"},
                        {"name": "llama2", "modified_at": "2024-01-01"},
                    ]
                },
            )
        )

        result = await adapter.health_check()

        assert result["status"] == "ok"
        assert result["model"] == "glm-ocr"
        assert result["loaded"] is True
        assert "available_models" in result

    @respx.mock
    async def test_health_check_model_not_loaded(self, adapter: OllamaAdapter) -> None:
        """Test health check when model is not loaded."""
        respx.get("http://localhost:11434/api/tags").mock(
            return_value=Response(
                200,
                json={"models": [{"name": "other-model"}]},
            )
        )

        result = await adapter.health_check()

        assert result["status"] == "ok"
        assert result["model"] == "glm-ocr"
        assert result["loaded"] is False

    @respx.mock
    async def test_health_check_service_down(self, adapter: OllamaAdapter) -> None:
        """Test health check when Ollama service is down."""
        respx.get("http://localhost:11434/api/tags").mock(
            return_value=Response(503, text="Service Unavailable")
        )

        result = await adapter.health_check()

        assert result["status"] == "error"
        assert result["model"] == "glm-ocr"
        assert "error" in result

    async def test_health_check_connection_error(self, adapter: OllamaAdapter) -> None:
        """Test health check with connection error."""
        with patch.object(
            adapter.client,
            "get",
            side_effect=ConnectError("Connection refused"),
        ):
            result = await adapter.health_check()

            assert result["status"] == "error"
            assert "Connection refused" in result["error"]
