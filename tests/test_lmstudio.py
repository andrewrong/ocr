"""Tests for LM Studio adapter.

This module tests the LM Studio OCR adapter with mocked HTTP responses.
"""

from unittest.mock import AsyncMock, patch

import pytest
import respx
from httpx import ConnectError, HTTPStatusError, Response

from src.models.lmstudio import LMStudioAdapter


class TestLMStudioAdapterInit:
    """Tests for LMStudioAdapter initialization."""

    def test_init_with_default_timeout(self) -> None:
        """Test adapter initialization with default timeout."""
        adapter = LMStudioAdapter(
            host="localhost",
            port=1234,
            model="glm-ocr",
        )

        assert adapter.base_url == "http://localhost:1234"
        assert adapter.model == "glm-ocr"
        assert adapter.timeout == 60

    def test_init_with_custom_timeout(self) -> None:
        """Test adapter initialization with custom timeout."""
        adapter = LMStudioAdapter(
            host="127.0.0.1",
            port=8080,
            model="custom-model",
            timeout=120,
        )

        assert adapter.base_url == "http://127.0.0.1:8080"
        assert adapter.model == "custom-model"
        assert adapter.timeout == 120


class TestLMStudioAdapterRecognize:
    """Tests for LMStudioAdapter.recognize() method."""

    @pytest.fixture
    def adapter(self) -> LMStudioAdapter:
        """Create adapter instance for tests."""
        return LMStudioAdapter(
            host="localhost",
            port=1234,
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
    async def test_recognize_success(
        self,
        adapter: LMStudioAdapter,
        sample_image: AsyncMock,
    ) -> None:
        """Test successful text recognition."""
        # Mock the LM Studio API response (OpenAI-compatible format)
        route = respx.post("http://localhost:1234/v1/chat/completions").mock(
            return_value=Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": "Hello World",
                            },
                            "finish_reason": "stop",
                        }
                    ],
                    "model": "glm-ocr",
                },
            )
        )

        result = await adapter.recognize(sample_image, prompt="Text Recognition:")

        assert result["text"] == "Hello World"
        assert result["confidence"] is None
        assert "raw_response" in result
        assert route.called

        # Verify request payload (OpenAI vision format)
        request = route.calls[0].request
        import json

        payload = json.loads(request.content)
        assert payload["model"] == "glm-ocr"
        assert len(payload["messages"]) == 1
        assert payload["messages"][0]["role"] == "user"

        # Verify content is an array with text and image
        content = payload["messages"][0]["content"]
        assert isinstance(content, list)
        assert content[0]["type"] == "text"
        assert content[1]["type"] == "image_url"

    @respx.mock
    async def test_recognize_with_custom_prompt(
        self,
        adapter: LMStudioAdapter,
        sample_image: AsyncMock,
    ) -> None:
        """Test recognition with custom prompt."""
        route = respx.post("http://localhost:1234/v1/chat/completions").mock(
            return_value=Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {"role": "assistant", "content": "Formula: E=mc²"},
                            "finish_reason": "stop",
                        }
                    ],
                    "model": "glm-ocr",
                },
            )
        )

        result = await adapter.recognize(
            sample_image,
            prompt="Formula Recognition:",
        )

        assert result["text"] == "Formula: E=mc²"

        # Verify custom prompt was sent (OpenAI vision format)
        request = route.calls[0].request
        import json

        payload = json.loads(request.content)
        content = payload["messages"][0]["content"]
        assert content[0]["type"] == "text"
        assert content[0]["text"] == "Formula Recognition:"
        assert content[1]["type"] == "image_url"

    @respx.mock
    async def test_recognize_http_error(
        self,
        adapter: LMStudioAdapter,
        sample_image: AsyncMock,
    ) -> None:
        """Test handling of HTTP error response."""
        respx.post("http://localhost:1234/v1/chat/completions").mock(
            return_value=Response(500, text="Internal Server Error")
        )

        with pytest.raises(HTTPStatusError):
            await adapter.recognize(sample_image)

    async def test_recognize_connection_error(
        self,
        adapter: LMStudioAdapter,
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


class TestLMStudioAdapterHealthCheck:
    """Tests for LMStudioAdapter.health_check() method."""

    @pytest.fixture
    def adapter(self) -> LMStudioAdapter:
        """Create adapter instance for tests."""
        return LMStudioAdapter(
            host="localhost",
            port=1234,
            model="glm-ocr",
        )

    @respx.mock
    async def test_health_check_success(self, adapter: LMStudioAdapter) -> None:
        """Test successful health check."""
        # Mock the models endpoint (OpenAI-compatible)
        respx.get("http://localhost:1234/v1/models").mock(
            return_value=Response(
                200,
                json={
                    "data": [
                        {"id": "glm-ocr", "object": "model"},
                        {"id": "llama2", "object": "model"},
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
    async def test_health_check_model_not_loaded(self, adapter: LMStudioAdapter) -> None:
        """Test health check when model is not loaded."""
        respx.get("http://localhost:1234/v1/models").mock(
            return_value=Response(
                200,
                json={"data": [{"id": "other-model", "object": "model"}]},
            )
        )

        result = await adapter.health_check()

        assert result["status"] == "ok"
        assert result["model"] == "glm-ocr"
        assert result["loaded"] is False

    @respx.mock
    async def test_health_check_service_down(self, adapter: LMStudioAdapter) -> None:
        """Test health check when LM Studio service is down."""
        respx.get("http://localhost:1234/v1/models").mock(
            return_value=Response(503, text="Service Unavailable")
        )

        result = await adapter.health_check()

        assert result["status"] == "error"
        assert result["model"] == "glm-ocr"
        assert "error" in result

    async def test_health_check_connection_error(self, adapter: LMStudioAdapter) -> None:
        """Test health check with connection error."""
        with patch.object(
            adapter.client,
            "get",
            side_effect=ConnectError("Connection refused"),
        ):
            result = await adapter.health_check()

            assert result["status"] == "error"
            assert "Connection refused" in result["error"]
