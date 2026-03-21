#!/bin/bash
# OCR Service Docker 镜像构建脚本
# 使用语义化版本号: https://semver.org/

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 读取版本号
VERSION_FILE="$(dirname "$0")/../VERSION"
if [ -f "$VERSION_FILE" ]; then
    VERSION=$(cat "$VERSION_FILE" | tr -d '[:space:]')
else
    echo -e "${RED}❌ VERSION 文件不存在${NC}"
    exit 1
fi

# 支持命令行覆盖版本号
if [ -n "$1" ]; then
    VERSION="$1"
    echo -e "${YELLOW}⚠️  使用命令行版本: $VERSION${NC}"
fi

echo -e "${GREEN}🚀 构建 OCR Service Docker 镜像${NC}"
echo "================================"
echo -e "版本号: ${GREEN}$VERSION${NC}"
echo ""

# 验证版本号格式 (语义化版本: x.y.z)
if ! [[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo -e "${RED}❌ 版本号格式错误，应为 x.y.z (如 0.1.0)${NC}"
    exit 1
fi

# 解析版本号
MAJOR=$(echo "$VERSION" | cut -d. -f1)
MINOR=$(echo "$VERSION" | cut -d. -f2)
PATCH=$(echo "$VERSION" | cut -d. -f3)

echo "📋 构建标签:"
echo "  - ocr-service:$VERSION     (完整版本)"
echo "  - ocr-service:$MAJOR.$MINOR   (次要版本)"
echo "  - ocr-service:latest       (最新)"
echo "  - ocr-service:stable       (稳定版)"
echo ""

# 确认构建
if [ -z "$SKIP_CONFIRM" ]; then
    read -p "确认构建? (y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${YELLOW}⚠️  已取消${NC}"
        exit 0
    fi
fi

cd "$(dirname "$0")/.."

echo "🔨 开始构建..."
docker build \
    --build-arg VERSION="$VERSION" \
    --build-arg BUILD_TIME="$(date -u +'%Y-%m-%dT%H:%M:%SZ')" \
    -t "ocr-service:$VERSION" \
    -t "ocr-service:$MAJOR.$MINOR" \
    -t "ocr-service:latest" \
    -t "ocr-service:stable" \
    .

if [ $? -eq 0 ]; then
    echo ""
    echo -e "${GREEN}✅ 构建成功!${NC}"
    echo ""
    docker images ocr-service --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}\t{{.CreatedSince}}" | grep -E "$VERSION|latest|stable|$MAJOR\\.$MINOR"
    echo ""
    echo "使用方式:"
    echo "  docker run -d --name ocr-service -p 8000:8000 ocr-service:$VERSION"
else
    echo -e "${RED}❌ 构建失败${NC}"
    exit 1
fi
