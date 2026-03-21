#!/bin/bash
# OCR Service Docker 启动脚本

set -e

echo "🚀 OCR Service Docker 启动脚本"
echo "================================"

# 检查 Docker
echo "📋 检查 Docker..."
if ! command -v docker &> /dev/null; then
    echo "❌ Docker 未安装"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose 未安装"
    exit 1
fi

echo "✅ Docker 已安装"

# 检查 .env 文件
echo ""
echo "📋 检查配置文件..."
if [ ! -f .env ]; then
    echo "⚠️  .env 文件不存在，从 .env.example 复制..."
    cp .env.example .env
    echo "✅ 已创建 .env 文件，请根据需要修改配置"
fi

# 检测操作系统并给出 Ollama 配置建议
echo ""
echo "📋 检测操作系统..."
OS=$(uname -s)
case "$OS" in
    Darwin)
        echo "✅ macOS 检测到"
        echo "   建议使用: OLLAMA_HOST=host.docker.internal"
        ;;
    Linux)
        echo "✅ Linux 检测到"
        echo "   建议使用以下方式之一:"
        echo "   1. OLLAMA_HOST=172.17.0.1 (docker0 网桥 IP)"
        echo "   2. 在 docker-compose.yml 中启用 network_mode: host"
        ;;
    MINGW*|CYGWIN*|MSYS*)
        echo "✅ Windows 检测到"
        echo "   建议使用: OLLAMA_HOST=host.docker.internal"
        ;;
esac

# 检查 Ollama
echo ""
echo "📋 检查 Ollama..."
OLLAMA_HOST=$(grep OLLAMA_HOST .env | cut -d= -f2 | tr -d ' ')
OLLAMA_HOST=${OLLAMA_HOST:-host.docker.internal}
OLLAMA_PORT=$(grep OLLAMA_PORT .env | cut -d= -f2 | tr -d ' ')
OLLAMA_PORT=${OLLAMA_PORT:-11434}

# 如果是 host.docker.internal，在宿主机上测试 localhost
TEST_HOST="localhost"
if [ "$OLLAMA_HOST" = "host.docker.internal" ]; then
    TEST_HOST="localhost"
else
    TEST_HOST="$OLLAMA_HOST"
fi

if curl -s "http://${TEST_HOST}:${OLLAMA_PORT}/api/tags" > /dev/null 2>&1; then
    echo "✅ Ollama 正在运行 (${TEST_HOST}:${OLLAMA_PORT})"
else
    echo "⚠️  无法连接到 Ollama (${TEST_HOST}:${OLLAMA_PORT})"
    echo ""
    echo "请确保:"
    echo "1. Ollama 已安装并运行: ollama serve"
    echo "2. Ollama 配置允许外部访问: export OLLAMA_HOST=0.0.0.0"
    echo "3. .env 中的 OLLAMA_HOST 配置正确"
    echo ""
    read -p "是否继续启动? (y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# 检查 GLM-OCR 模型
echo ""
echo "📋 检查 GLM-OCR 模型..."
OLLAMA_MODEL=$(grep OLLAMA_MODEL .env | cut -d= -f2 | tr -d ' ')
OLLAMA_MODEL=${OLLAMA_MODEL:-glm-ocr}

if curl -s "http://${TEST_HOST}:${OLLAMA_PORT}/api/tags" | grep -q "$OLLAMA_MODEL"; then
    echo "✅ $OLLAMA_MODEL 模型已存在"
else
    echo "⚠️  $OLLAMA_MODEL 模型未找到"
    echo "正在拉取模型（这可能需要几分钟）..."
    ollama pull "$OLLAMA_MODEL" || {
        echo "❌ 模型拉取失败"
        echo "请手动执行: ollama pull $OLLAMA_MODEL"
        exit 1
    }
fi

# 构建并启动
echo ""
echo "📋 构建并启动服务..."
docker-compose down 2>/dev/null || true
docker-compose build
docker-compose up -d

# 等待服务启动
echo ""
echo "⏳ 等待服务启动..."
for i in {1..30}; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo ""
        echo "✅ OCR Service 启动成功!"
        echo ""
        echo "服务地址: http://localhost:8000"
        echo "API 文档: http://localhost:8000/docs"
        echo ""
        echo "测试命令:"
        echo "  curl http://localhost:8000/health"
        echo ""
        echo "查看日志:"
        echo "  docker-compose logs -f"
        echo ""
        echo "停止服务:"
        echo "  docker-compose down"
        exit 0
    fi
    sleep 1
    echo -n "."
done

echo ""
echo "❌ 服务启动超时"
echo "请检查日志: docker-compose logs"
exit 1
