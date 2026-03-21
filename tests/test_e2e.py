"""End-to-end tests using real HTTP requests.

These tests verify the full flow including Ollama integration.
Run these when Ollama is running locally with glm-ocr model.
"""

import subprocess
from io import BytesIO

import pytest
from PIL import Image

# Check if Ollama is available
ollama_available = (
    subprocess.run(
        ["curl", "-s", "http://localhost:11434/api/tags"],
        capture_output=True,
    ).returncode
    == 0
)


@pytest.mark.skipif(not ollama_available, reason="Ollama not available")
def test_health_endpoint_real():
    """Test health check with real Ollama backend."""
    import httpx

    response = httpx.get("http://localhost:8000/health", timeout=5)
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "healthy"
    assert "ollama" in data["backends"]


@pytest.mark.skipif(not ollama_available, reason="Ollama not available")
def test_ocr_endpoint_real():
    """Test OCR with real Ollama backend."""
    import httpx

    # Create test image
    img = Image.new("RGB", (300, 100), color="white")
    from PIL import ImageDraw, ImageFont

    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 30)
    except Exception:
        font = ImageFont.load_default()
    draw.text((20, 30), "Test ABC 123", fill="black", font=font)

    img_buffer = BytesIO()
    img.save(img_buffer, format="PNG")
    img_buffer.seek(0)

    # Send real HTTP request
    files = {"file": ("test.png", img_buffer, "image/png")}
    data = {"strategy": "ollama", "prompt": "Text Recognition:"}

    response = httpx.post(
        "http://localhost:8000/ocr",
        files=files,
        data=data,
        timeout=60,
    )

    assert response.status_code == 200
    result = response.json()
    assert result["success"] is True
    assert "Test ABC 123" in result["data"]["text"]
    print(f"✅ Real OCR result: {result['data']['text']}")
