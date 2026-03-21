"""Tests for API routes.

This module tests the FastAPI endpoints with mocked dependencies.
"""

from io import BytesIO
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
from PIL import Image


class TestHealthEndpoint:
    """Tests for /health endpoint."""

    def test_health_returns_status(self, client: TestClient) -> None:
        """Test that health endpoint returns service status."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "backends" in data


class TestOCREndpoint:
    """Tests for /ocr endpoint."""

    def test_ocr_without_file_returns_422(self, client: TestClient) -> None:
        """Test that OCR endpoint requires file."""
        response = client.post("/ocr")

        assert response.status_code == 422

    def test_ocr_with_valid_image(
        self,
        client: TestClient,
        mock_router: AsyncMock,
    ) -> None:
        """Test OCR with valid image file."""
        # Create test image
        img = Image.new("RGB", (100, 100), color="white")
        img_buffer = BytesIO()
        img.save(img_buffer, format="PNG")
        img_buffer.seek(0)

        # Mock router response
        from src.api.schemas import ImageInfo, OCRResultData

        mock_result = OCRResultData(
            text="Recognized text",
            format="text",
            model="ollama",
            processing_time=1.23,
            confidence=None,
            image_info=ImageInfo(width=100, height=100, format="PNG"),
        )
        mock_router.route.return_value = mock_result

        # Override dependency
        from src.api.routes import get_router
        from src.main import app

        app.dependency_overrides[get_router] = lambda: mock_router

        try:
            response = client.post(
                "/ocr",
                files={"file": ("test.png", img_buffer, "image/png")},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["data"]["text"] == "Recognized text"
            assert data["data"]["model"] == "ollama"
        finally:
            app.dependency_overrides.clear()

    def test_ocr_with_strategy_param(
        self,
        client: TestClient,
        mock_router: AsyncMock,
    ) -> None:
        """Test OCR with strategy parameter."""
        img = Image.new("RGB", (100, 100), color="white")
        img_buffer = BytesIO()
        img.save(img_buffer, format="PNG")
        img_buffer.seek(0)

        from src.api.schemas import ImageInfo, OCRResultData

        mock_result = OCRResultData(
            text="Text",
            format="text",
            model="ollama",
            processing_time=0.5,
            confidence=None,
            image_info=ImageInfo(width=100, height=100, format="PNG"),
        )
        mock_router.route.return_value = mock_result

        from src.api.routes import get_router
        from src.main import app

        app.dependency_overrides[get_router] = lambda: mock_router

        try:
            response = client.post(
                "/ocr",
                files={"file": ("test.png", img_buffer, "image/png")},
                data={"strategy": "accurate"},
            )

            assert response.status_code == 200
            # Verify strategy was passed to router
            call_kwargs = mock_router.route.call_args[1]
            assert call_kwargs["strategy"] == "accurate"
        finally:
            app.dependency_overrides.clear()

    def test_ocr_router_error_returns_500(
        self,
        client: TestClient,
        mock_router: AsyncMock,
    ) -> None:
        """Test that router errors return 500."""
        img = Image.new("RGB", (100, 100), color="white")
        img_buffer = BytesIO()
        img.save(img_buffer, format="PNG")
        img_buffer.seek(0)

        mock_router.route.side_effect = Exception("Router error")

        from src.api.routes import get_router
        from src.main import app

        app.dependency_overrides[get_router] = lambda: mock_router

        try:
            response = client.post(
                "/ocr",
                files={"file": ("test.png", img_buffer, "image/png")},
            )

            assert response.status_code == 500
            data = response.json()
            assert "detail" in data
        finally:
            app.dependency_overrides.clear()

    def test_ocr_invalid_strategy_returns_400(
        self,
        client: TestClient,
        mock_router: AsyncMock,
    ) -> None:
        """Test that invalid strategy returns 400."""
        img = Image.new("RGB", (100, 100), color="white")
        img_buffer = BytesIO()
        img.save(img_buffer, format="PNG")
        img_buffer.seek(0)

        mock_router.route.side_effect = ValueError("Unknown strategy: invalid")

        from src.api.routes import get_router
        from src.main import app

        app.dependency_overrides[get_router] = lambda: mock_router

        try:
            response = client.post(
                "/ocr",
                files={"file": ("test.png", img_buffer, "image/png")},
                data={"strategy": "invalid"},
            )

            assert response.status_code == 400
            data = response.json()
            assert "detail" in data
        finally:
            app.dependency_overrides.clear()
