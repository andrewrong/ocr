# OCR Service API 文档

## 基本信息

| 项目 | 值 |
|------|-----|
| **服务地址** | `http://localhost:8000` |
| **协议** | HTTP REST |
| **数据格式** | JSON |
| **字符编码** | UTF-8 |

---

## API 端点概览

| 方法 | 端点 | 描述 |
|------|------|------|
| GET | `/health` | 健康检查 |
| POST | `/ocr` | 图片文字识别 |

---

## 1. 健康检查

### 请求

```http
GET /health
```

### 响应

**成功 (200 OK)**

```json
{
  "status": "healthy",
  "version": "0.1.0",
  "backends": {
    "ollama": {
      "status": "ok",
      "model": "glm-ocr",
      "loaded": true,
      "available_models": ["glm-ocr", "llama2"]
    },
    "accurate": {
      "status": "ok",
      "model": "glm-ocr",
      "loaded": true
    }
  }
}
```

**字段说明**

| 字段 | 类型 | 说明 |
|------|------|------|
| `status` | string | 服务状态，固定为 `"healthy"` |
| `version` | string | API 版本号 |
| `backends` | object | 各后端状态，键为后端名称 |
| `backends.*.status` | string | `"ok"` 或 `"error"` |
| `backends.*.model` | string | 当前配置的模型名 |
| `backends.*.loaded` | boolean | 模型是否已加载 |
| `backends.*.available_models` | array | 可选，列出可用模型 |

### 使用场景

- 服务启动前检查可用性
- 定期监控服务健康状态
- 检查后端模型是否可用

---

## 2. OCR 文字识别

### 请求

```http
POST /ocr
Content-Type: multipart/form-data
```

### 请求参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `file` | File | ✅ | - | 图片文件 (PNG/JPEG/GIF/WebP)，>2MB 会自动压缩 |
| `strategy` | string | ❌ | `"auto"` | 识别策略 |
| `prompt` | string | ❌ | `"Text Recognition:"` | 提示词 |
| `format` | string | ❌ | `"text"` | 输出格式 |
| `language` | string | ❌ | `"auto"` | 语言提示 |

**图片自动压缩说明**：
- 文件 > 2MB 时自动压缩
- 保持文字可读性（质量 85%）
- 最大尺寸限制 1920px
- 压缩信息会在响应中返回

**strategy 可选值**
- `"auto"` - 自动选择
- `"ollama"` - 使用 Ollama/GLM-OCR
- `"accurate"` - 高精度模式（当前等同于 ollama）
- `"fast"` - 快速模式（预留，暂未实现）

**prompt 建议值**
- `"Text Recognition:"` - 通用文字识别
- `"Formula Recognition:"` - 公式识别
- `"Table Recognition:"` - 表格识别

### 响应

**成功 (200 OK)**

```json
{
  "success": true,
  "data": {
    "text": "识别出的文字内容...",
    "format": "text",
    "model": "ollama",
    "confidence": null,
    "processing_time": 1.23,
    "image_info": {
      "width": 1920,
      "height": 1080,
      "format": "PNG"
    },
    "optimization": {
      "original_size_mb": 5.2,
      "optimized_size_mb": 0.68,
      "compression_ratio": "86.9%",
      "was_resized": true
    }
  }
}
```

**注意**：`optimization` 字段仅在图片被压缩时出现

**字段说明**

| 字段 | 类型 | 说明 |
|------|------|------|
| `success` | boolean | 识别是否成功 |
| `data.text` | string | 识别出的文字内容 |
| `data.format` | string | 输出格式 |
| `data.model` | string | 实际使用的模型 |
| `data.confidence` | number/null | 置信度（0-1），可能为 null |
| `data.processing_time` | number | 处理耗时（秒） |
| `data.image_info.width` | integer | 图片宽度 |
| `data.image_info.height` | integer | 图片高度 |
| `data.image_info.format` | string | 图片格式 |

**失败 (400/500)**

```json
{
  "success": false,
  "data": null,
  "error": "错误描述信息"
}
```

或 FastAPI 标准错误格式：

```json
{
  "detail": "错误描述信息"
}
```

---

## 调用示例

### cURL

```bash
# 健康检查
curl http://localhost:8000/health

# OCR 识别（最简单）
curl -X POST \
  http://localhost:8000/ocr \
  -F "file=@screenshot.png"

# OCR 识别（完整参数）
curl -X POST \
  http://localhost:8000/ocr \
  -F "file=@document.jpg" \
  -F "strategy=ollama" \
  -F "prompt=Text Recognition:" \
  -F "format=text" \
  -F "language=chi_sim"
```

### Python

```python
import httpx

# 健康检查
response = httpx.get("http://localhost:8000/health")
print(response.json())

# OCR 识别
with open("screenshot.png", "rb") as f:
    files = {"file": ("screenshot.png", f, "image/png")}
    data = {
        "strategy": "ollama",
        "prompt": "Text Recognition:",
    }
    response = httpx.post(
        "http://localhost:8000/ocr",
        files=files,
        data=data,
        timeout=60
    )

result = response.json()
if result["success"]:
    print(f"识别结果: {result['data']['text']}")
    print(f"耗时: {result['data']['processing_time']:.2f}秒")
else:
    print(f"识别失败: {result['error']}")
```

### JavaScript/TypeScript

```typescript
// 健康检查
const health = await fetch('http://localhost:8000/health').then(r => r.json());
console.log(health);

// OCR 识别
const formData = new FormData();
formData.append('file', imageFile); // File 对象
formData.append('strategy', 'ollama');
formData.append('prompt', 'Text Recognition:');

const result = await fetch('http://localhost:8000/ocr', {
  method: 'POST',
  body: formData,
}).then(r => r.json());

if (result.success) {
  console.log('识别结果:', result.data.text);
  console.log('耗时:', result.data.processing_time);
}
```

### Go

```go
package main

import (
    "bytes"
    "io"
    "mime/multipart"
    "net/http"
    "os"
)

func main() {
    // 构建 multipart/form-data
    var buf bytes.Buffer
    writer := multipart.NewWriter(&buf)
    
    file, _ := os.Open("screenshot.png")
    defer file.Close()
    
    part, _ := writer.CreateFormFile("file", "screenshot.png")
    io.Copy(part, file)
    
    writer.WriteField("strategy", "ollama")
    writer.WriteField("prompt", "Text Recognition:")
    writer.Close()
    
    // 发送请求
    req, _ := http.NewRequest("POST", "http://localhost:8000/ocr", &buf)
    req.Header.Set("Content-Type", writer.FormDataContentType())
    
    client := &http.Client{}
    resp, _ := client.Do(req)
    defer resp.Body.Close()
    
    // 解析响应...
}
```

---

## 错误码

| HTTP 状态码 | 场景 | 说明 |
|-------------|------|------|
| 200 | 成功 | 请求处理成功 |
| 400 | 请求错误 | 参数无效、图片格式错误、不支持的策略 |
| 422 | 验证错误 | 缺少必填参数（如 file） |
| 500 | 服务器错误 | OCR 处理失败、后端服务不可用 |

### 常见错误

| 错误信息 | 原因 | 解决方式 |
|----------|------|----------|
| `Empty file` | 上传了空文件 | 检查文件是否可读 |
| `Invalid image` | 图片格式不支持或损坏 | 使用 PNG/JPEG 格式 |
| `Unknown strategy: xxx` | 策略参数错误 | 使用 auto/ollama/accurate |
| `Connection failed` | Ollama 服务未启动 | 检查 Ollama 是否运行 |

---

## 性能参考

| 图片大小 | 预估耗时 | 说明 |
|----------|----------|------|
| < 500KB | 0.5-2s | 普通截图 |
| 1-2MB | 2-5s | 高清文档 |
| > 5MB | 5-15s | 建议先压缩图片 |

**优化建议**
- 图片分辨率建议不超过 2000x2000
- 文字清晰的图片识别更快更准确
- 首次请求可能有模型加载延迟（5-10s）

---

## 配置说明

服务端可通过环境变量配置：

```bash
# 服务配置
OCR_SERVICE_HOST=0.0.0.0
OCR_SERVICE_PORT=8000

# Ollama 配置
OLLAMA_HOST=localhost
OLLAMA_PORT=11434
OLLAMA_MODEL=glm-ocr
OLLAMA_TIMEOUT=60

# 路由配置
OCR_ROUTER_DEFAULT_STRATEGY=ollama

# 图片压缩配置
OPTIMIZE_MAX_SIZE_MB=2        # 触发压缩的文件大小阈值（MB），0=禁用
OPTIMIZE_MAX_DIMENSION=1920   # 最大图片尺寸（像素）
OPTIMIZE_QUALITY=85           # JPEG 压缩质量（50-95）
```

**禁用图片压缩**：
```bash
OPTIMIZE_MAX_SIZE_MB=0
```

---

## 版本历史

| 版本 | 日期 | 更新内容 |
|------|------|----------|
| 0.1.0 | 2026-03-21 | 初始版本，支持 Ollama + GLM-OCR |

---

## 联系与支持

如有问题，请检查：
1. Ollama 服务是否运行：`ollama list`
2. GLM-OCR 模型是否已下载：`ollama pull glm-ocr`
3. 服务日志查看启动详情
