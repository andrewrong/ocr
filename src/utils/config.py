"""Configuration management.

This module provides Pydantic-based configuration management
for the OCR service.
"""

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ServiceConfig(BaseSettings):
    """Service-level configuration.

    Attributes:
        name: Service name identifier.
        host: Host address to bind to.
        port: Port number to listen on.
        debug: Enable debug mode.
    """

    model_config = SettingsConfigDict(env_prefix="OCR_SERVICE_")

    name: str = Field(default="ocr-service", description="Service name")
    host: str = Field(default="0.0.0.0", description="Host to bind to")
    port: int = Field(default=8000, ge=1, le=65535, description="Port to listen on")
    debug: bool = Field(default=False, description="Debug mode")


class RouterConfig(BaseSettings):
    """Router configuration.

    Attributes:
        default_strategy: Default routing strategy.
    """

    model_config = SettingsConfigDict(env_prefix="OCR_ROUTER_")

    default_strategy: Literal["auto", "fast", "accurate", "ollama", "lmstudio"] = Field(
        default="lmstudio",
        description="Default routing strategy",
    )


class OllamaConfig(BaseSettings):
    """Ollama backend configuration.

    Attributes:
        enabled: Whether this backend is enabled.
        host: Ollama server hostname.
        port: Ollama server port.
        model: Model name to use.
        timeout: Request timeout in seconds.
        keep_alive: How long to keep model loaded.
    """

    model_config = SettingsConfigDict(env_prefix="OLLAMA_")

    enabled: bool = Field(default=False, description="Enable Ollama backend")
    host: str = Field(default="localhost", description="Ollama host")
    port: int = Field(default=11434, ge=1, le=65535, description="Ollama port")
    model: str = Field(default="glm-ocr", description="Model name")
    timeout: int = Field(default=60, ge=1, description="Request timeout in seconds")
    keep_alive: str = Field(default="5m", description="Keep-alive duration")


class LMStudioConfig(BaseSettings):
    """LM Studio backend configuration.

    Attributes:
        enabled: Whether this backend is enabled.
        host: LM Studio server hostname.
        port: LM Studio server port.
        model: Model name to use.
        timeout: Request timeout in seconds.
    """

    model_config = SettingsConfigDict(env_prefix="LMSTUDIO_")

    enabled: bool = Field(default=True, description="Enable LM Studio backend")
    host: str = Field(default="localhost", description="LM Studio host")
    port: int = Field(default=1234, ge=1, le=65535, description="LM Studio port")
    model: str = Field(default="glm-ocr", description="Model name")
    timeout: int = Field(default=60, ge=1, description="Request timeout in seconds")


class PaddleConfig(BaseSettings):
    """PaddleOCR backend configuration (placeholder).

    Attributes:
        enabled: Whether this backend is enabled.
        use_gpu: Whether to use GPU acceleration.
        lang: Language code(s) to use.
    """

    model_config = SettingsConfigDict(env_prefix="PADDLE_")

    enabled: bool = Field(default=False, description="Enable PaddleOCR backend")
    use_gpu: bool = Field(default=False, description="Use GPU acceleration")
    lang: str = Field(default="ch_sim+eng", description="Language codes")


class TesseractConfig(BaseSettings):
    """Tesseract backend configuration (placeholder).

    Attributes:
        enabled: Whether this backend is enabled.
        lang: Language code(s) to use.
        psm: Page segmentation mode.
    """

    model_config = SettingsConfigDict(env_prefix="TESSERACT_")

    enabled: bool = Field(default=False, description="Enable Tesseract backend")
    lang: str = Field(default="chi_sim+eng", description="Language codes")
    psm: int = Field(default=6, ge=0, le=13, description="Page segmentation mode")


class BackendsConfig(BaseSettings):
    """Aggregate backend configurations."""

    ollama: OllamaConfig = Field(default_factory=OllamaConfig)
    lmstudio: LMStudioConfig = Field(default_factory=LMStudioConfig)
    paddle: PaddleConfig = Field(default_factory=PaddleConfig)
    tesseract: TesseractConfig = Field(default_factory=TesseractConfig)


class ImageOptimizationConfig(BaseSettings):
    """Image optimization configuration.

    Attributes:
        max_dimension: Maximum width or height in pixels.
        max_size_mb: Target maximum file size in MB (0 to disable).
        quality: JPEG compression quality (1-95).
    """

    model_config = SettingsConfigDict(env_prefix="OPTIMIZE_")

    max_dimension: int = Field(
        default=1920,
        ge=640,
        le=4096,
        description="Maximum image dimension in pixels",
    )
    max_size_mb: int = Field(
        default=2,
        ge=0,
        le=50,
        description="Target maximum file size in MB (0=disable)",
    )
    quality: int = Field(
        default=85,
        ge=50,
        le=95,
        description="JPEG compression quality",
    )

    @property
    def enabled(self) -> bool:
        """Check if optimization is enabled."""
        return self.max_size_mb > 0


class Config(BaseSettings):
    """Main application configuration.

    This class aggregates all configuration sections and provides
    a single entry point for accessing settings.

    Example:
        >>> config = Config()
        >>> print(config.service.port)
        >>> print(config.backends.ollama.model)
    """

    model_config = SettingsConfigDict(
        env_prefix="OCR_",
        yaml_file="config/config.yaml",
        yaml_file_encoding="utf-8",
    )

    service: ServiceConfig = Field(default_factory=ServiceConfig)
    router: RouterConfig = Field(default_factory=RouterConfig)
    backends: BackendsConfig = Field(default_factory=BackendsConfig)
    optimization: ImageOptimizationConfig = Field(default_factory=ImageOptimizationConfig)
