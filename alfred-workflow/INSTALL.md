# Alfred Workflow 快速安装

## 1. 安装 Workflow

```bash
# 方法 1: 命令行安装
open alfred-workflow/OCR-Screenshot.alfredworkflow

# 方法 2: 双击文件
# 在 Finder 中找到 OCR-Screenshot.alfredworkflow，双击
```

## 2. 配置快捷键

1. 打开 Alfred Preferences (`Cmd + ,`)
2. 找到 "OCR Screenshot" Workflow
3. 点击左侧的 Hotkey 图标
4. 按下你想要的快捷键组合（建议 `Cmd + Shift + O`）

## 3. 首次使用授权

截图需要屏幕录制权限，首次使用时会弹出提示：

1. 打开 **系统设置** → **隐私与安全性** → **屏幕录制**
2. 勾选 **Alfred 5**
3. 重启 Alfred

## 4. 测试

1. 按快捷键（如 `Cmd + Shift + O`）
2. 鼠标拖动选区截图
3. 等待 1-3 秒
4. 文字自动复制到剪贴板

## 常见问题

**Q: 提示 "OCR 服务无响应"**
```bash
# 确保 OCR 服务已启动
cd /path/to/ocr-service
docker-compose up -d

# 测试服务
curl http://localhost:8000/health
```

**Q: 想修改 OCR 服务地址**
1. Alfred Preferences → 找到 Workflow
2. 点击右上角 `[x]` 图标（Workflow Environment Variables）
3. 修改 `OCR_HOST` 和 `OCR_PORT`

**Q: 快捷键冲突**
- 在 Workflow 设置中更换快捷键
- 或在 系统设置 → 键盘 → 键盘快捷键 中查看冲突
