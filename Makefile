# OCR Service Makefile
# 用于构建、标记和运行 Docker 镜像

# 读取版本号
VERSION := $(shell cat VERSION | tr -d '\n')
# 镜像名称
IMAGE_NAME := ocr-service
# 构建时间
BUILD_TIME := $(shell date -u +"%Y-%m-%dT%H:%M:%SZ")

.PHONY: help build tag push run test clean

help: ## 显示帮助信息
	@echo "OCR Service Makefile"
	@echo ""
	@echo "用法: make [target]"
	@echo ""
	@echo "可用目标:"
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-15s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

build: ## 构建 Docker 镜像
	@echo "Building $(IMAGE_NAME):$(VERSION)..."
	docker build \
		--build-arg VERSION=$(VERSION) \
		--build-arg BUILD_TIME=$(BUILD_TIME) \
		-t $(IMAGE_NAME):$(VERSION) \
		-t $(IMAGE_NAME):latest \
		.

tag: build ## 构建并添加额外的 tag
	@echo "Tagged: $(IMAGE_NAME):$(VERSION), $(IMAGE_NAME):latest"

tag-dev: build ## 构建并添加 dev tag
	docker tag $(IMAGE_NAME):$(VERSION) $(IMAGE_NAME):dev
	@echo "Tagged: $(IMAGE_NAME):$(VERSION), $(IMAGE_NAME):latest, $(IMAGE_NAME):dev"

push: ## 推送 latest 标签到 registry (需配置 REGISTRY)
	@if [ -z "$(REGISTRY)" ]; then \
		echo "Error: REGISTRY not set. Usage: make push REGISTRY=your-registry.com"; \
		exit 1; \
	fi
	docker tag $(IMAGE_NAME):latest $(REGISTRY)/$(IMAGE_NAME):latest
	docker tag $(IMAGE_NAME):latest $(REGISTRY)/$(IMAGE_NAME):$(VERSION)
	docker push $(REGISTRY)/$(IMAGE_NAME):latest
	docker push $(REGISTRY)/$(IMAGE_NAME):$(VERSION)
	@echo "Pushed: $(REGISTRY)/$(IMAGE_NAME):{latest,$(VERSION)}"

run: ## 运行容器 (连接本地 LM Studio)
	docker run -d \
		--name $(IMAGE_NAME) \
		-p 8000:8000 \
		--add-host=host.docker.internal:host-gateway \
		-e LMSTUDIO_HOST=host.docker.internal \
		-e LMSTUDIO_PORT=1234 \
		$(IMAGE_NAME):latest

run-ollama: ## 运行容器 (连接本地 Ollama)
	docker run -d \
		--name $(IMAGE_NAME) \
		-p 8000:8000 \
		--add-host=host.docker.internal:host-gateway \
		-e OLLAMA_HOST=host.docker.internal \
		-e OLLAMA_PORT=11434 \
		-e OCR_ROUTER_DEFAULT_STRATEGY=ollama \
		$(IMAGE_NAME):latest

stop: ## 停止容器
	docker stop $(IMAGE_NAME) || true
	docker rm $(IMAGE_NAME) || true

logs: ## 查看容器日志
	docker logs -f $(IMAGE_NAME)

test: ## 运行测试
	@echo "Running tests..."
	uv run pytest -v

test-coverage: ## 运行测试并生成覆盖率报告
	@echo "Running tests with coverage..."
	uv run pytest --cov=src --cov-report=html

clean: ## 清理未使用的 Docker 资源
	docker system prune -f
	@echo "Cleaned up Docker resources"

fmt: ## 格式化代码
	uv run ruff format .

lint: ## 检查代码
	uv run ruff check .

check: fmt lint ## 运行所有代码检查

version: ## 显示当前版本
	@echo "Version: $(VERSION)"
	@echo "Build Time: $(BUILD_TIME)"
