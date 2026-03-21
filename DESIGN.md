# OCR Service 设计方案

## 1. 架构概述

一个基于 Python/FastAPI 的 OCR 后端服务，支持多种 OCR 引擎，初期优先使用 Ollama + GLM-OCR，架构预留扩展性。

```
┌─────────────────────────────────────────────────────────────────┐
│                      OCR Service (Python/FastAPI)               │
├─────────────────────────────────────────────────────────────────┤
│  API Layer                                                       │
│  ├── POST /ocr              # 通用 OCR 接口                      │
│  ├── POST /ocr/steam        # 流式响应（预留）                   │
│  └── GET  /health           # 健康检查（含后端状态）              │
├─────────────────────────────────────────────────────────────────┤
│  Core Layer                                                      │
│  ├── Router                                                        │
│  │   ├── strategy: auto     # 自动选择（预留）                   │
│  │   ├── strategy: fast     # 轻量模型（Tesseract/PaddleOCR）    │
│  │   └── strategy: accurate # 高精度模型（GLM-OCR）              │
│  ├── ImagePreprocessor    # 图像预处理                           │
│  └── PostProcessor        # 后处理（格式化/Markdown）            │
├─────────────────────────────────────────────────────────────────┤
│  Backend Adapters (统一接口)                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │OllamaAdapter │  │PaddleAdapter │  │Tesseract     │          │
│  │ (Phase 1)    │  │ (Phase 2)    │  │ (Phase 2)    │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
│       │                                                          │
│       └──────────────────┬──────────────────────┘               │
│                          ▼                                       │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  Ollama Service (外部进程)                                  │ │
│  │  - GLM-OCR 模型                                            │ │
│  │  - HTTP API: localhost:11434                               │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## 2. 技术栈

| 组件 | 选型 | 说明 |
|------|------|------|
| Web 框架 | FastAPI | 异步、自动文档、类型提示 |
| 配置管理 | Pydantic Settings | 环境变量 + YAML 配置文件 |
| HTTP 客户端 | httpx | 异步 HTTP，调用 Ollama |
| 图像处理 | Pillow | 基础图像操作 |
| OCR 引擎 | Ollama + GLM-OCR | 第一阶段主力 |
| 日志 | structlog | 结构化日志 |

## 3. 目录结构

```
ocr-service/
├── config/
│   └── config.yaml         # 配置文件
├── src/
│   ├── __init__.py
│   ├── main.py             # FastAPI 应用入口
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py       # API 路由定义
│   │   └── schemas.py      # Pydantic 模型
│   ├── core/
│   │   ├── __init__.py
│   │   ├── router.py       # 模型路由逻辑
│   │   ├── preprocessor.py # 图像预处理
│   │   └── postprocessor.py# 后处理
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py         # 抽象基类
│   │   └── ollama.py       # Ollama 适配器
│   └── utils/
│       ├── __init__.py
│       └── image.py        # 图像工具函数
├── tests/
│   ├── __init__.py
│   ├── conftest.py         # pytest 配置
│   └── test_*.py           # 测试文件
├── scripts/
│   └── start.sh            # 启动脚本
├── pyproject.toml          # 依赖配置
└── README.md               # 使用说明
```

## 4. 配置设计

```yaml
# config/config.yaml
service:
  name: "ocr-service"
  host: "0.0.0.0"
  port: 8000
  debug: false

# OCR 路由配置
router:
  # 默认策略: auto | fast | accurate | ollama
  default_strategy: "ollama"
  
  # 自动路由规则（预留）
  rules:
    - name: "small_image"
      condition: "size < 500KB"
      strategy: "fast"
    - name: "complex_doc"
      condition: "size > 2MB"
      strategy: "accurate"

# 后端配置
backends:
  ollama:
    enabled: true
    host: "localhost"
    port: 11434
    model: "glm-ocr"
    timeout: 60
    # 保持模型在内存的时间
    keep_alive: "5m"
  
  # 预留：轻量级模型
  paddle:
    enabled: false
    use_gpu: false
    lang: "ch_sim+eng"
  
  tesseract:
    enabled: false
    lang: "chi_sim+eng"
    psm: 6
```

## 5. API 设计

### 5.1 通用 OCR 接口

```http
POST /ocr
Content-Type: multipart/form-data
```

**Request:**
```python
{
    "file": <image_file>,           # 必需：图片文件
    "strategy": "auto",             # 可选：策略选择
    "prompt": "Text Recognition:",  # 可选：自定义提示
    "format": "text",               # 可选：输出格式 (text|markdown|json)
    "language": "auto"              # 可选：语言提示
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "text": "识别的文本内容...",
        "format": "text",
        "model": "glm-ocr",
        "confidence": null,
        "processing_time": 1.23,
        "image_info": {
            "width": 1920,
            "height": 1080,
            "format": "PNG"
        }
    }
}
```

### 5.2 健康检查

```http
GET /health
```

**Response:**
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

## 6. 核心组件设计

### 6.1 适配器基类

```python
# src/models/base.py
from abc import ABC, abstractmethod
from PIL import Image
from typing import Any


class OCRAdapter(ABC):
    """OCR 适配器抽象基类"""
    
    name: str = ""
    
    @abstractmethod
    async def recognize(self, image: Image.Image, **kwargs) -> dict[str, Any]:
        """
        识别图像中的文本
        
        Args:
            image: PIL Image 对象
            **kwargs: 额外参数（prompt, language 等）
            
        Returns:
            {
                "text": str,
                "confidence": float | None,
                "raw_response": Any
            }
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> dict[str, Any]:
        """检查后端健康状态"""
        pass
```

### 6.2 Ollama 适配器

```python
# src/models/ollama.py
import httpx
from PIL import Image
import io
import base64


class OllamaAdapter(OCRAdapter):
    name = "ollama"
    
    def __init__(self, host: str, port: int, model: str, timeout: int = 60):
        self.base_url = f"http://{host}:{port}"
        self.model = model
        self.timeout = timeout
        self.client = httpx.AsyncClient(timeout=timeout)
    
    async def recognize(self, image: Image.Image, **kwargs) -> dict[str, Any]:
        # 1. 图像转 base64
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        img_b64 = base64.b64encode(buffer.getvalue()).decode()
        
        # 2. 构造消息
        prompt = kwargs.get("prompt", "Text Recognition:")
        messages = [{
            "role": "user",
            "content": prompt,
            "images": [img_b64]
        }]
        
        # 3. 调用 Ollama
        response = await self.client.post(
            f"{self.base_url}/api/chat",
            json={
                "model": self.model,
                "messages": messages,
                "stream": False
            }
        )
        response.raise_for_status()
        result = response.json()
        
        return {
            "text": result["message"]["content"],
            "confidence": None,  # GLM-OCR 不返回置信度
            "raw_response": result
        }
```

### 6.3 路由层

```python
# src/core/router.py
class ModelRouter:
    """OCR 模型路由器"""
    
    def __init__(self, config: Config):
        self.config = config
        self.adapters: dict[str, OCRAdapter] = {}
        self._load_adapters()
    
    def _load_adapters(self):
        """根据配置加载适配器"""
        if self.config.backends.ollama.enabled:
            self.adapters["ollama"] = OllamaAdapter(
                **self.config.backends.ollama.model_dump()
            )
            self.adapters["accurate"] = self.adapters["ollama"]
    
    async def route(self, image: Image.Image, strategy: str = "auto", **kwargs) -> OCRResult:
        """
        根据策略选择模型进行识别
        
        Args:
            image: 输入图像
            strategy: 路由策略 (auto|fast|accurate|具体模型名)
        """
        # 1. 确定使用哪个适配器
        adapter_name = self._select_adapter(strategy, image)
        adapter = self.adapters.get(adapter_name)
        
        if not adapter:
            raise UnsupportedStrategyError(f"Unknown strategy: {strategy}")
        
        # 2. 执行识别
        start_time = time.time()
        result = await adapter.recognize(image, **kwargs)
        processing_time = time.time() - start_time
        
        return OCRResult(
            text=result["text"],
            model=adapter.name,
            processing_time=processing_time,
            **result
        )
    
    def _select_adapter(self, strategy: str, image: Image.Image) -> str:
        """根据策略和图像特征选择适配器"""
        if strategy != "auto":
            return strategy
        
        # TODO: 实现智能路由逻辑
        # 目前直接返回默认策略
        return self.config.router.default_strategy
```

## 7. 部署方案

### 7.1 本地开发

```bash
# 1. 安装依赖
uv sync

# 2. 启动 Ollama（需提前安装）
ollama serve

# 3. 拉取模型（首次）
ollama pull glm-ocr

# 4. 启动服务
uv run python src/main.py
```

### 7.2 生产部署

```bash
# 使用进程管理器（如 supervisor/pm2）
# 或使用 Docker Compose（后期可添加）
```

## 8. 扩展计划

| Phase | 功能 | 说明 |
|-------|------|------|
| Phase 1 | Ollama + GLM-OCR | 当前目标，快速可用 |
| Phase 2 | 轻量模型集成 | PaddleOCR/Tesseract，快速响应 |
| Phase 3 | 智能路由 | 根据图像特征自动选择模型 |
| Phase 4 | MLX 后端 | 替换 Ollama 直接调用 MLX |
| Phase 5 | 批处理/流式 | 大文档、PDF 处理 |

## 9. 风险评估

| 风险 | 影响 | 缓解措施 |
|------|------|----------|
| Ollama 启动失败 | 高 | 健康检查接口，启动时检测 |
| GLM-OCR 首次加载慢 | 中 | 服务启动时预热，或接受延迟 |
| 大图像内存溢出 | 中 | 图像预处理限制尺寸 |
| 并发性能不足 | 低 | Ollama 排队处理，后期可换 MLX |
