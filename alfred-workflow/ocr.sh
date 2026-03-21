#!/bin/bash

# OCR Alfred Workflow
# 截图并识别文字

# 配置（从 Alfred 环境变量读取）
OCR_HOST="${OCR_HOST:-localhost}"
OCR_PORT="${OCR_PORT:-8000}"
OCR_URL="http://${OCR_HOST}:${OCR_PORT}/ocr"

# 临时文件
TMP_DIR="/tmp/alfred-ocr-$$"
mkdir -p "$TMP_DIR"
SCREENSHOT_FILE="$TMP_DIR/screenshot.png"

echo "📸 请选区截图..."

# 截图（交互式选区）
screencapture -i "$SCREENSHOT_FILE"

# 检查是否成功截图
if [ ! -f "$SCREENSHOT_FILE" ]; then
    echo "❌ 截图失败或已取消"
    rm -rf "$TMP_DIR"
    exit 1
fi

# 获取文件大小
FILE_SIZE=$(stat -f%z "$SCREENSHOT_FILE")
echo "📸 截图完成: $(($FILE_SIZE / 1024))KB"
echo "🔍 正在识别..."
echo ""

# 调用 OCR 服务
RESPONSE=$(curl -s -X POST \
    -F "file=@$SCREENSHOT_FILE" \
    -F "strategy=ollama" \
    -F "prompt=Text Recognition:" \
    --max-time 60 \
    "$OCR_URL" 2>/dev/null)

# 清理临时文件
rm -rf "$TMP_DIR"

# 解析结果
if [ -z "$RESPONSE" ]; then
    echo "❌ OCR 服务无响应"
    echo "请确保服务运行在 $OCR_URL"
    exit 1
fi

# 提取文字
TEXT=$(echo "$RESPONSE" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    if data.get('success'):
        print(data['data']['text'])
    else:
        print('ERROR:', data.get('error', 'Unknown error'), file=sys.stderr)
        sys.exit(1)
except Exception as e:
    print('ERROR:', str(e), file=sys.stderr)
    sys.exit(1)
" 2>&1)

if [ $? -ne 0 ]; then
    echo "❌ $TEXT"
    exit 1
fi

# 复制到剪贴板
echo "$TEXT" | pbcopy

# 输出结果
echo "✅ 已复制到剪贴板:"
echo "─────────────────"
echo "$TEXT"
