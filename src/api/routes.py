"""API routes for OCR service.

This module defines the FastAPI endpoints for the OCR service.
"""

import io
import logging
import time
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from PIL import Image

from src.api.schemas import OCRResponse
from src.core.router import ModelRouter
from src.utils.config import Config
from src.utils.image import optimize_image

logger = logging.getLogger(__name__)

# Module-level router instance (for dependency injection)
_router_instance: ModelRouter | None = None


def get_router() -> ModelRouter:
    """Get or create the ModelRouter instance.

    Returns:
        ModelRouter instance.

    Raises:
        RuntimeError: If router has not been initialized.
    """
    if _router_instance is None:
        raise RuntimeError("Router not initialized. Call init_router() first.")
    return _router_instance


def init_router(config: Config) -> ModelRouter:
    """Initialize the ModelRouter with configuration.

    Args:
        config: Application configuration.

    Returns:
        Initialized ModelRouter.
    """
    global _router_instance
    _router_instance = ModelRouter(config)
    logger.info("API router initialized")
    return _router_instance


api_router = APIRouter()


@api_router.get("/health")
async def health_check(
    router: Annotated[ModelRouter, Depends(get_router)],
) -> dict[str, Any]:
    """Health check endpoint.

    Returns service status and backend availability.

    Args:
        router: Injected ModelRouter instance.

    Returns:
        Dictionary with service status.
    """
    backend_status = await router.health_check()

    return {
        "status": "healthy",
        "version": "0.1.0",
        "backends": backend_status,
    }


@api_router.post("/ocr", response_model=OCRResponse)
async def ocr_endpoint(
    router: Annotated[ModelRouter, Depends(get_router)],
    file: Annotated[UploadFile, File(...)],
    strategy: Annotated[str, Form()] = "auto",
    prompt: Annotated[str, Form()] = "Text Recognition:",
    format: Annotated[str, Form()] = "text",
    language: Annotated[str, Form()] = "auto",
) -> OCRResponse:
    """OCR endpoint for text recognition.

    Accepts an image file and returns recognized text.

    Args:
        router: Injected ModelRouter instance.
        file: Uploaded image file.
        strategy: Routing strategy (auto, fast, accurate, ollama).
        prompt: Custom prompt for the OCR model.
        format: Output format (text, markdown, json, html).
        language: Language hint.

    Returns:
        OCRResponse with recognized text or error.

    Raises:
        HTTPException: If file is invalid or processing fails.
    """
    try:
        # Read and validate image
        contents = await file.read()
        original_size = len(contents)
        
        if not contents:
            raise HTTPException(status_code=400, detail="Empty file")
        
        logger.info(
            "OCR request received",
            extra={
                "file_name": file.filename,
                "original_size_mb": round(original_size / (1024 * 1024), 2),
                "original_size_bytes": original_size,
            },
        )

        # Load optimization config
        opt_config = Config().optimization

        # Optimize image if enabled and needed
        if opt_config.enabled:
            contents, optimize_meta = optimize_image(
                contents,
                max_dimension=opt_config.max_dimension,
                max_file_size=opt_config.max_size_mb * 1024 * 1024,
                quality=opt_config.quality,
            )

            if optimize_meta["was_resized"] or optimize_meta["was_recompressed"]:
                logger.info(
                    "Image optimized",
                    extra={
                        "original_size_mb": round(optimize_meta["original_size_mb"], 2),
                        "optimized_size_mb": round(optimize_meta["optimized_size_mb"], 2),
                        "compression_ratio": optimize_meta["compression_percent"],
                        "was_resized": optimize_meta["was_resized"],
                        "original_dimensions": optimize_meta.get("original_dimensions"),
                        "optimized_dimensions": optimize_meta.get("optimized_dimensions"),
                    },
                )
            else:
                logger.info("Image skipped optimization (already optimal)")
        else:
            optimize_meta = {"was_resized": False, "was_recompressed": False}

        # Open image with PIL
        try:
            image = Image.open(io.BytesIO(contents))
            image.load()  # Force load to validate image
        except Exception as e:
            logger.warning("Invalid image file", extra={"error": str(e)})
            raise HTTPException(status_code=400, detail=f"Invalid image: {e!s}") from e

        logger.debug(
            "Processing OCR request",
            extra={
                "file_name": file.filename,
                "strategy": strategy,
                "format": format,
            },
        )

        # Process with router and measure time
        process_start = time.time()
        result = await router.route(
            image,
            strategy=strategy,
            prompt=prompt,
            format=format,
            language=language,
        )
        process_time = time.time() - process_start
        
        logger.info(
            "OCR processing completed",
            extra={
                "processing_time_sec": round(process_time, 2),
                "strategy": strategy,
                "model": result.model if hasattr(result, "model") else "unknown",
            },
        )

        # Add optimization metadata if image was compressed
        if optimize_meta.get("was_resized") or optimize_meta.get("was_recompressed"):
            from src.api.schemas import OptimizationInfo

            result = result.model_copy(
                update={
                    "optimization": OptimizationInfo(
                        original_size_mb=round(optimize_meta["original_size_mb"], 2),
                        optimized_size_mb=round(optimize_meta["optimized_size_mb"], 2),
                        compression_ratio=optimize_meta["compression_percent"],
                        was_resized=optimize_meta["was_resized"],
                    )
                }
            )

        return OCRResponse(success=True, data=result)

    except ValueError as e:
        logger.warning("Invalid request", extra={"error": str(e)})
        raise HTTPException(status_code=400, detail=str(e)) from e
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("OCR processing failed")
        raise HTTPException(
            status_code=500,
            detail=f"Processing failed: {e!s}",
        ) from e
