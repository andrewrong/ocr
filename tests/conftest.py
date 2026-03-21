"""pytest configuration file."""

from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def sample_image_data():
    """Sample image data for tests."""
    return b"\x89PNG\r\n\x1a\n" + b"\x00" * 100


@pytest.fixture
def valid_ocr_request_data():
    """Valid OCR request data."""
    return {
        "strategy": "ollama",
        "prompt": "Text Recognition:",
        "format": "text",
        "language": "auto",
    }


@pytest.fixture
def mock_router():
    """Create mock router for API tests."""
    return AsyncMock()


@pytest.fixture
def client():
    """Create test client for FastAPI app."""
    # Import here to avoid issues when app is not yet created
    from src.main import app

    return TestClient(app)
