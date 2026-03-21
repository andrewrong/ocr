"""Image processing utilities.

This module provides image optimization and preprocessing functions.
"""

import io
import logging
from typing import Any

from PIL import Image

logger = logging.getLogger(__name__)

# 默认配置
DEFAULT_MAX_DIMENSION = 1920  # 最长边像素
DEFAULT_MAX_FILE_SIZE = 2 * 1024 * 1024  # 2MB
DEFAULT_QUALITY = 85  # JPEG quality
DEFAULT_DPI = (150, 150)  # 屏幕截图通常不需要打印 DPI


def optimize_image(
    image_bytes: bytes,
    max_dimension: int = DEFAULT_MAX_DIMENSION,
    max_file_size: int = DEFAULT_MAX_FILE_SIZE,
    quality: int = DEFAULT_QUALITY,
    min_dimension: int = 800,  # 最小尺寸，避免压缩过度
) -> tuple[bytes, dict[str, Any]]:
    """Optimize image for OCR processing.

    This function reduces image file size while maintaining OCR-readable quality
    by resizing large images and compressing with appropriate quality settings.

    Args:
        image_bytes: Original image bytes.
        max_dimension: Maximum width or height in pixels.
        max_file_size: Target maximum file size in bytes.
        quality: JPEG quality (1-95, higher is better).
        min_dimension: Minimum dimension to avoid over-compression.

    Returns:
        Tuple of (optimized_image_bytes, metadata_dict).
        Metadata contains: original_size, optimized_size, original_dimensions,
        optimized_dimensions, compression_ratio, was_resized, was_recompressed.

    Example:
        >>> with open('large_screenshot.png', 'rb') as f:
        ...     optimized, meta = optimize_image(f.read())
        ...     print(f"Compressed {meta['compression_ratio']:.1%}")
    """
    original_size = len(image_bytes)
    metadata = {
        "original_size": original_size,
        "original_size_mb": original_size / (1024 * 1024),
    }

    # 如果文件已经很小，直接返回（不处理尺寸）
    if original_size <= max_file_size * 0.8:  # 留 20% 缓冲
        logger.debug("Image already optimized, skipping", extra={"size": original_size})
        metadata.update(
            {
                "optimized_size": original_size,
                "compression_ratio": 0.0,
                "was_resized": False,
                "was_recompressed": False,
            }
        )
        return image_bytes, metadata

    # 打开图片
    img = Image.open(io.BytesIO(image_bytes))
    original_format = img.format or "PNG"
    original_mode = img.mode
    original_width, original_height = img.size

    metadata.update(
        {
            "original_dimensions": (original_width, original_height),
            "original_format": original_format,
        }
    )

    # 打开图片
    img = Image.open(io.BytesIO(image_bytes))
    original_format = img.format or "PNG"
    original_mode = img.mode
    original_width, original_height = img.size

    metadata.update(
        {
            "original_dimensions": (original_width, original_height),
            "original_format": original_format,
        }
    )

    logger.debug(
        "Optimizing image",
        extra={
            "original_size": original_size,
            "dimensions": f"{original_width}x{original_height}",
            "format": original_format,
        },
    )

    # 步骤 1: 转换为 RGB（去除 alpha 通道，减少大小）
    if original_mode in ("RGBA", "P"):
        # 创建白色背景
        background = Image.new("RGB", img.size, (255, 255, 255))
        if original_mode == "RGBA":
            background.paste(img, mask=img.split()[3])  # 使用 alpha 通道作为 mask
        else:
            background.paste(img)
        img = background
        logger.debug("Converted to RGB", extra={"original_mode": original_mode})

    # 步骤 2: 智能缩放（如果尺寸过大）
    was_resized = False
    width, height = img.size
    max_original = max(width, height)

    if max_original > max_dimension:
        # 计算缩放比例
        ratio = max_dimension / max_original
        new_width = int(width * ratio)
        new_height = int(height * ratio)

        # 确保不小于最小尺寸
        new_width = max(new_width, min_dimension)
        new_height = max(new_height, min_dimension)

        # 使用 LANCZOS 重采样（文字边缘清晰）
        img = img.resize((new_width, new_height), Image.LANCZOS)
        was_resized = True

        logger.debug(
            "Resized image",
            extra={
                "from": f"{width}x{height}",
                "to": f"{new_width}x{new_height}",
                "ratio": ratio,
            },
        )

    # 步骤 3: 智能压缩
    # 策略：优先尝试 PNG（无损），如果还大则用 JPEG
    was_recompressed = False
    best_result = None
    best_size = original_size

    # 尝试 1: 如果原图是 PNG，尝试优化后的 PNG
    if original_format == "PNG" or was_resized:
        buffer = io.BytesIO()
        img.save(buffer, format="PNG", optimize=True)
        png_size = buffer.tell()

        if png_size < best_size * 0.9:  # 只有明显变小才采用
            best_result = buffer.getvalue()
            best_size = png_size
            was_recompressed = True
            logger.debug("Optimized PNG", extra={"size": png_size})

    # 尝试 2: JPEG 压缩（通常更小）
    # 对于文字/截图，质量 85-90 足够 OCR 识别
    for jpeg_quality in [quality, max(70, quality - 10), max(60, quality - 20)]:
        buffer = io.BytesIO()
        # 使用渐进式 JPEG 和优化
        img.save(
            buffer,
            format="JPEG",
            quality=jpeg_quality,
            optimize=True,
            progressive=True,
            dpi=DEFAULT_DPI,
        )
        jpeg_size = buffer.tell()

        # 选择满足大小限制的最佳质量
        if jpeg_size < best_size:
            best_result = buffer.getvalue()
            best_size = jpeg_size
            was_recompressed = True
            logger.debug(
                "JPEG compression",
                extra={"quality": jpeg_quality, "size": jpeg_size},
            )

            # 如果已经满足目标大小，停止尝试更低质量
            if jpeg_size <= max_file_size:
                break

    # 如果没有找到更好的压缩方式，使用原图（或仅缩放后的图）
    if best_result is None:
        if was_resized:
            buffer = io.BytesIO()
            img.save(buffer, format=original_format if original_format != "RGBA" else "PNG")
            best_result = buffer.getvalue()
            best_size = len(best_result)
        else:
            best_result = image_bytes
            best_size = original_size

    # 计算压缩比例
    compression_ratio = (original_size - best_size) / original_size

    metadata.update(
        {
            "optimized_size": best_size,
            "optimized_size_mb": best_size / (1024 * 1024),
            "compression_ratio": compression_ratio,
            "compression_percent": f"{compression_ratio:.1%}",
            "optimized_dimensions": img.size,
            "was_resized": was_resized,
            "was_recompressed": was_recompressed,
            "format_changed": original_format not in ("JPEG", "JPG") and was_recompressed,
        }
    )

    logger.info(
        "Image optimization complete",
        extra={
            "original_mb": f"{original_size / (1024 * 1024):.2f}MB",
            "optimized_mb": f"{best_size / (1024 * 1024):.2f}MB",
            "saved": f"{compression_ratio:.1%}",
            "dimensions": f"{original_width}x{original_height} -> {img.size[0]}x{img.size[1]}",
        },
    )

    return best_result, metadata


def get_image_info(image_bytes: bytes) -> dict[str, Any]:
    """Get basic image information without full decode.

    Args:
        image_bytes: Image file bytes.

    Returns:
        Dictionary with image metadata.
    """
    img = Image.open(io.BytesIO(image_bytes))
    return {
        "format": img.format,
        "mode": img.mode,
        "dimensions": img.size,
        "width": img.width,
        "height": img.height,
        "file_size": len(image_bytes),
        "file_size_mb": len(image_bytes) / (1024 * 1024),
    }


def needs_optimization(
    image_bytes: bytes,
    max_file_size: int = DEFAULT_MAX_FILE_SIZE,
    max_dimension: int = DEFAULT_MAX_DIMENSION,
) -> bool:
    """Quick check if image needs optimization.

    Args:
        image_bytes: Image file bytes.
        max_file_size: Size threshold in bytes.
        max_dimension: Dimension threshold in pixels.

    Returns:
        True if image should be optimized.
    """
    # 检查文件大小
    if len(image_bytes) > max_file_size * 0.8:
        return True

    # 检查尺寸（快速检查，不加载完整图片）
    try:
        img = Image.open(io.BytesIO(image_bytes))
        width, height = img.size
        if max(width, height) > max_dimension:
            return True
    except Exception:
        pass

    return False
