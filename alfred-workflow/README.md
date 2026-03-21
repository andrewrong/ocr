# OCR Screenshot - Alfred Workflow

Alfred Workflow for OCR screenshot - 截图并自动识别文字

## 功能

- 🔥 快捷键触发截图
- 🔍 自动调用 OCR 服务识别文字
- 📋 结果自动复制到剪贴板
- ⚡️ 轻量快速，无需额外安装

## 安装

### 1. 前提要求

- [Alfred 5](https://www.alfredapp.com/) (需要 Powerpack)
- OCR 服务已启动 (`docker-compose up -d`)

### 2. 安装 Workflow

```bash
# 双击安装
open OCR-Screenshot.alfredworkflow
```

或手动:
1. 下载 `OCR-Screenshot.alfredworkflow`
2. 双击文件，Alfred 会自动安装

### 3. 配置快捷键

1. 打开 Alfred Preferences (`Cmd+,`)
2. 找到 "OCR Screenshot" Workflow
3. 双击左侧的 Hotkey 图标
4. 设置你喜欢的快捷键（默认 `Cmd+Shift+O`）

### 4. 配置 OCR 服务地址（可选）

如果 OCR 服务不在默认地址，点击 Workflow 右上角的 `[x]` 图标，设置环境变量:

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `OCR_HOST` | `localhost` | OCR 服务主机 |
| `OCR_PORT` | `8000` | OCR 服务端口 |

## 使用

### 方式 1: 快捷键（推荐）

1. 按 `Cmd+Shift+O` (或你设置的快捷键)
2. 鼠标选区截图
3. 等待 1-3 秒
4. 文字自动复制到剪贴板

### 方式 2: Alfred 命令

1. 唤起 Alfred (`Cmd+Space`)
2. 输入 `ocr`
3. 回车执行

## 工作流程

```
快捷键 → 选区截图 → 发送到 OCR 服务 → 识别文字 → 复制到剪贴板
```

## 故障排查

### "❌ OCR 服务无响应"

```bash
# 检查 OCR 服务是否运行
curl http://localhost:8000/health

# 如果没运行，启动它
cd /path/to/ocr-service
docker-compose up -d
```

### "❌ 截图失败"

首次使用需要授权屏幕录制:
1. 系统设置 → 隐私与安全性 → 屏幕录制
2. 确保 Alfred 已勾选

### 识别速度慢

- 首次识别可能需要 5-10 秒（模型加载）
- 后续识别通常 1-3 秒
- 大图片会自动压缩，不影响识别

## 文件说明

```
alfred-workflow/
├── info.plist              # Workflow 配置（核心）
├── ocr.sh                  # OCR 脚本
├── icon.png                # 图标（可选）
└── README.md               # 本文件
```

## 更新 Workflow

1. 删除旧版本（Alfred Preferences → 右键删除）
2. 双击新版本安装
3. 重新配置快捷键

## 卸载

Alfred Preferences → 找到 "OCR Screenshot" → 右键 → Delete

## License

MIT
