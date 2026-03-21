# OCR Service - Lightweight Proxy for Ollama
# 基于 Python 3.12 slim 镜像，优化资源占用

FROM python:3.12-slim

# 构建参数
ARG VERSION=0.1.0
ARG BUILD_TIME=unknown

# 设置版本信息环境变量（必须在 ARG 之后立即设置 ENV）
ENV APP_VERSION=$VERSION
ENV APP_BUILD_TIME=$BUILD_TIME

# 设置工作目录
WORKDIR /app

# 安装 uv 包管理器（快速、轻量）
RUN pip install --no-cache-dir uv

# 复制依赖配置
COPY pyproject.toml ./

# 安装生产依赖（不安装 dev 依赖）
RUN uv pip install --system --no-cache -e .

# 复制应用代码
COPY src/ ./src/
COPY config/ ./config/
COPY VERSION ./

# 创建非 root 用户（安全最佳实践）
RUN useradd -m -u 1000 ocr && chown -R ocr:ocr /app
USER ocr

# 暴露服务端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/health', timeout=5).raise_for_status()"

# 启动命令
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV WEB_CONCURRENCY=1
ENV UVICORN_LIMIT_CONCURRENCY=200

# 启动时显示版本信息
CMD ["sh", "-c", "echo \"Starting OCR Service v${APP_VERSION} (built: ${APP_BUILD_TIME})\" && exec uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers ${WEB_CONCURRENCY} --limit-concurrency ${UVICORN_LIMIT_CONCURRENCY} --loop uvloop --http httptools --proxy-headers --forwarded-allow-ips '*'"]
