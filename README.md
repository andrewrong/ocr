# OCR Service

A Python-based OCR service with configurable backends, currently supporting Ollama + GLM-OCR.

## Features

- 🚀 **FastAPI** - High-performance async web framework
- 🔧 **Configurable Backends** - Support for multiple OCR engines
- 📊 **Structured Logging** - JSON-formatted logs for production
- 🧪 **Full Test Coverage** - Comprehensive test suite with pytest
- 🔍 **Health Checks** - Monitor backend availability

## Quick Start

### Option 1: Docker 部署（推荐）

```bash
# 1. 克隆仓库并进入目录
cd ocr-service

# 2. 使用版本化镜像（推荐）
docker pull ocr-service:0.1.0
docker run -d \
  --name ocr-service \
  -p 8000:8000 \
  --env-file .env \
  ocr-service:0.1.0

# 或使用启动脚本（自动检查配置、拉取模型、启动服务）
# ./scripts/start.sh

# 或手动构建：
# ./scripts/build.sh          # 构建当前版本
# docker-compose up -d
```

### Option 2: 本地开发

```bash
# 1. 安装依赖
uv sync --extra dev

# 2. 拉取 GLM-OCR 模型
ollama pull glm-ocr

# 3. 启动服务
uv run python src/main.py
```

The service will be available at `http://localhost:8000`.

## API Endpoints

### Health Check

```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "backends": {
    "ollama": {
      "status": "ok",
      "model": "glm-ocr",
      "loaded": true
    }
  }
}
```

### OCR

```bash
curl -X POST \
  http://localhost:8000/ocr \
  -F "file=@screenshot.png" \
  -F "strategy=ollama" \
  -F "prompt=Text Recognition:"
```

Response:
```json
{
  "success": true,
  "data": {
    "text": "Recognized text content...",
    "format": "text",
    "model": "ollama",
    "processing_time": 1.23,
    "image_info": {
      "width": 1920,
      "height": 1080,
      "format": "PNG"
    }
  }
}
```

## Configuration

### 方式 1: 环境变量（推荐，适合 Docker）

编辑 `.env` 文件：

```bash
# 服务配置
OCR_SERVICE_HOST=0.0.0.0
OCR_SERVICE_PORT=8000

# Ollama 配置（Docker 环境下需要特殊配置）
# macOS/Windows: host.docker.internal
# Linux: 172.17.0.1 或宿主机 IP
OLLAMA_HOST=host.docker.internal
OLLAMA_PORT=11434
OLLAMA_MODEL=glm-ocr

# 并发配置
WEB_CONCURRENCY=1
UVICORN_LIMIT_CONCURRENCY=200
```

**重要**: Docker 环境下访问宿主机 Ollama 需要正确配置 `OLLAMA_HOST`：

| 系统 | 推荐配置 | 说明 |
|------|----------|------|
| macOS | `OLLAMA_HOST=host.docker.internal` | Docker Desktop 支持 |
| Windows | `OLLAMA_HOST=host.docker.internal` | Docker Desktop 支持 |
| Linux | `OLLAMA_HOST=172.17.0.1` | docker0 网桥 IP |

同时确保 Ollama 允许外部访问：
```bash
export OLLAMA_HOST=0.0.0.0
ollama serve
```

### 方式 2: 配置文件

编辑 `config/config.yaml`：

```yaml
service:
  host: "0.0.0.0"
  port: 8000

backends:
  ollama:
    enabled: true
    host: "localhost"
    port: 11434
    model: "glm-ocr"
```

详细部署指南见 [DEPLOY.md](DEPLOY.md)

## Development

### Run Tests

```bash
uv run pytest
```

### Lint & Format

```bash
uv run ruff check .
uv run ruff format .
```

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Client    │────▶│   Docker    │────▶│   Router    │
└─────────────┘     │  Container  │     └──────┬──────┘
                    │ (Lightweight│            │
                    │   Proxy)    │            │
                    └─────────────┘            │
                           │                   │
                           │ HTTP              │
                           │                   │
                    ┌──────┴──────┐           │
                    │  host.docker│◀──────────┘
                    │  .internal  │    HTTP
                    └──────┬──────┘
                           │
                           ▼
                    ┌─────────────┐
                    │   Ollama    │
                    │  (Host)     │
                    └─────────────┘
```

**特点**:
- 🐳 **Docker 轻量部署**: 仅 512MB 内存，1 CPU 核心
- ⚡ **高并发支持**: 异步架构，可同时处理 200+ 连接
- 🔌 **灵活配置**: 通过环境变量配置 Ollama 连接

## License

MIT

## 版本管理

本项目使用[语义化版本](https://semver.org/)（Semantic Versioning）：

```
版本格式: MAJOR.MINOR.PATCH
示例: 0.1.0

MAJOR: 不兼容的 API 修改
MINOR: 向下兼容的功能新增
PATCH: 向下兼容的问题修复
```

### 构建指定版本

```bash
# 构建当前版本（读取 VERSION 文件）
./scripts/build.sh

# 构建指定版本
./scripts/build.sh 0.2.0

# 查看所有镜像
docker images ocr-service
```

### 版本升级

```bash
# 升级 PATCH 版本 (0.1.0 → 0.1.1)
./scripts/release.sh patch

# 升级 MINOR 版本 (0.1.0 → 0.2.0)
./scripts/release.sh minor

# 升级 MAJOR 版本 (0.1.0 → 1.0.0)
./scripts/release.sh major
```

### 使用特定版本

```yaml
# docker-compose.yml
services:
  ocr-service:
    image: ocr-service:0.1.0  # 使用固定版本
    # image: ocr-service:latest  # 使用最新版本
    # image: ocr-service:stable  # 使用稳定版本
```

### 版本标签说明

| 标签 | 说明 | 使用场景 |
|------|------|----------|
| `0.1.0` | 完整版本号 | 生产环境，确保稳定性 |
| `0.1` | 次要版本 | 自动获取补丁更新 |
| `latest` | 最新构建 | 开发测试 |
| `stable` | 稳定版 | 等同于最近发布的正式版 |

