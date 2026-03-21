#!/bin/bash
# OCR Service 版本发布脚本
# 用法: ./scripts/release.sh [patch|minor|major]

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

VERSION_FILE="$(dirname "$0")/../VERSION"
CURRENT_VERSION=$(cat "$VERSION_FILE" | tr -d '[:space:]')

echo -e "${BLUE}🚀 OCR Service 版本发布${NC}"
echo "======================="
echo -e "当前版本: ${GREEN}$CURRENT_VERSION${NC}"
echo ""

# 解析版本号
MAJOR=$(echo "$CURRENT_VERSION" | cut -d. -f1)
MINOR=$(echo "$CURRENT_VERSION" | cut -d. -f2)
PATCH=$(echo "$CURRENT_VERSION" | cut -d. -f3)

# 确定版本升级类型
TYPE="${1:-patch}"

case "$TYPE" in
    major)
        NEW_MAJOR=$((MAJOR + 1))
        NEW_MINOR=0
        NEW_PATCH=0
        ;;
    minor)
        NEW_MAJOR=$MAJOR
        NEW_MINOR=$((MINOR + 1))
        NEW_PATCH=0
        ;;
    patch)
        NEW_MAJOR=$MAJOR
        NEW_MINOR=$MINOR
        NEW_PATCH=$((PATCH + 1))
        ;;
    *)
        echo -e "${RED}❌ 未知版本类型: $TYPE${NC}"
        echo "用法: $0 [patch|minor|major]"
        exit 1
        ;;
esac

NEW_VERSION="$NEW_MAJOR.$NEW_MINOR.$NEW_PATCH"

echo -e "升级类型: ${YELLOW}$TYPE${NC}"
echo -e "新版本: ${GREEN}$NEW_VERSION${NC}"
echo ""

# 确认
read -p "确认发布新版本 $NEW_VERSION? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}⚠️  已取消${NC}"
    exit 0
fi

# 更新版本文件
echo "$NEW_VERSION" > "$VERSION_FILE"
echo -e "${GREEN}✅ 版本号已更新: $CURRENT_VERSION → $NEW_VERSION${NC}"

# 更新 docker-compose.yml 中的版本标签
cd "$(dirname "$0")/.."
if [ -f "docker-compose.yml" ]; then
    # 备份原文件
    cp docker-compose.yml "docker-compose.yml.bak.$(date +%Y%m%d%H%M%S)"
    echo -e "${GREEN}✅ docker-compose.yml 已备份${NC}"
fi

echo ""
echo -e "${BLUE}📋 下一步操作:${NC}"
echo "1. 构建镜像:"
echo -e "   ${GREEN}./scripts/build.sh${NC}"
echo ""
echo "2. 测试镜像:"
echo -e "   ${GREEN}docker run --rm ocr-service:$NEW_VERSION python -c 'print(\"OK\")'${NC}"
echo ""
echo "3. 推送镜像（如果需要）:"
echo -e "   ${GREEN}docker tag ocr-service:$NEW_VERSION your-registry/ocr-service:$NEW_VERSION${NC}"
echo -e "   ${GREEN}docker push your-registry/ocr-service:$NEW_VERSION${NC}"
echo ""
echo -e "${YELLOW}💡 提示: 如需撤销，恢复版本文件:${NC}"
echo "   git checkout VERSION"
