"""Main entry point for OCR service.

This module initializes and runs the FastAPI application.
"""

import logging

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import api_router, init_router
from src.utils.config import Config


def setup_logging(debug: bool = False) -> None:
    """Configure structured logging.

    Args:
        debug: Enable debug logging level.
    """
    level = logging.DEBUG if debug else logging.INFO

    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer() if not debug else structlog.dev.ConsoleRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    logging.basicConfig(
        level=level,
        format="%(message)s",
    )


def create_app(config: Config | None = None) -> FastAPI:
    """Create and configure FastAPI application.

    Args:
        config: Application configuration. If None, loads from environment.

    Returns:
        Configured FastAPI application.
    """
    if config is None:
        config = Config()

    # Setup logging
    setup_logging(config.service.debug)
    logger = structlog.get_logger()

    # Create FastAPI app
    app = FastAPI(
        title="OCR Service",
        description="OCR service with configurable backends (Ollama, etc.)",
        version="0.1.0",
        debug=config.service.debug,
    )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Initialize router
    try:
        init_router(config)
    except Exception as e:
        logger.error("Failed to initialize router", error=str(e))
        # Continue anyway - health check will show backend status

    # Include API routes
    app.include_router(api_router)

    logger.info(
        "Application created",
        extra={
            "host": config.service.host,
            "port": config.service.port,
            "debug": config.service.debug,
        },
    )

    return app


def main() -> None:
    """Main entry point for running the service."""
    import uvicorn

    config = Config()

    # Create app (but don't store it globally to allow test isolation)
    app = create_app(config)

    uvicorn.run(
        app,
        host=config.service.host,
        port=config.service.port,
    )


# Global app instance for uvicorn
config = Config()
app = create_app(config)


if __name__ == "__main__":
    main()
