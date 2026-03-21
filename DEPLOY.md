# Docker 部署指南

## 快速开始

```bash
# 1. 确保 .env 配置正确
cp .env.example .env

# 2. 构建并启动
docker-compose up -d

# 3. 检查状态
docker-compose ps
docker-compose logs -f

# 4. 测试
curl http://localhost:8000/health
```

---

## 关键配置：Ollama 连接

### macOS / Windows

默认配置即可，Docker Desktop 支持 `host.docker.internal`：

```bash
# .env
OLLAMA_HOST=host.docker.internal
OLLAMA_PORT=11434
```

确保 Ollama 已启动并允许外部连接：

```bash
# 启动 Ollama（在宿主机上执行）
ollama serve
```

### Linux

Linux 下 Docker 不支持 `host.docker.internal`，有三种解决方案：

#### 方案 1：使用宿主机 IP（推荐）

```bash
# 查看 docker0 网桥 IP
ip addr show docker0
# 通常是 172.17.0.1

# .env
OLLAMA_HOST=172.17.0.1
OLLAMA_PORT=11434
```

#### 方案 2：使用 host 网络模式

修改 `docker-compose.yml`，取消注释：

```yaml
services:
  ocr-service:
    network_mode: host  # 使用宿主机网络
    # 注意：使用 host 模式时不需要 ports 映射
```

然后 `.env` 中配置：

```bash
OLLAMA_HOST=localhost
OLLAMA_PORT=11434
```

#### 方案 3：Ollama 也使用 Docker

如果 Ollama 也用 Docker 运行，使用同一网络：

```yaml
# docker-compose.yml
services:
  ollama:
    image: ollama/ollama
    volumes:
      - ollama:/root/.ollama
    networks:
      - ocr-network

  ocr-service:
    environment:
      - OLLAMA_HOST=ollama
    networks:
      - ocr-network
```

---

## 确保 Ollama 允许外部访问

Ollama 默认只监听 localhost，需要配置允许外部连接：

```bash
# 临时（当前终端）
export OLLAMA_HOST=0.0.0.0
ollama serve

# 永久（添加到 ~/.zshrc 或 ~/.bashrc）
echo 'export OLLAMA_HOST=0.0.0.0' >> ~/.zshrc
source ~/.zshrc
```

验证 Ollama 可访问：

```bash
# 在宿主机上
curl http://0.0.0.0:11434/api/tags

# 在 Docker 容器内（先进入容器）
docker exec -it ocr-service bash
curl http://172.17.0.1:11434/api/tags  # Linux
curl http://host.docker.internal:11434/api/tags  # macOS
```

---

## 资源配置说明

### 默认配置（docker-compose.yml）

```yaml
deploy:
  resources:
    limits:
      memory: 512M    # 最大内存
      cpus: '1.0'     # 最大 1 核 CPU
    reservations:
      memory: 128M    # 预留内存
      cpus: '0.25'    # 预留 CPU
```

### 调整资源配置

**更轻量级（内存紧张时）**：

```yaml
limits:
  memory: 256M
  cpus: '0.5'
```

**更高并发（CPU 充足时）**：

```yaml
# docker-compose.yml
environment:
  - WEB_CONCURRENCY=2  # 增加 worker 进程
  - UVICORN_LIMIT_CONCURRENCY=500  # 提高并发连接限制
```

---

## 常用命令

```bash
# 构建镜像
docker-compose build

# 启动服务（后台）
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down

# 重启
docker-compose restart

# 更新（拉取新代码后）
docker-compose down
docker-compose build --no-cache
docker-compose up -d

# 查看资源使用
docker stats ocr-service
```

---

## 故障排查

### 问题：连接 Ollama 失败

**症状**：健康检查显示 Ollama 状态为 `error`

**排查步骤**：

```bash
# 1. 确认 Ollama 在宿主机上运行
curl http://localhost:11434/api/tags

# 2. 确认 Ollama 监听 0.0.0.0
netstat -an | grep 11434  # 应该显示 0.0.0.0:11434

# 3. 从容器内测试连接
docker exec -it ocr-service python -c "
import httpx
response = httpx.get('http://OLLAMA_HOST:11434/api/tags')
print(response.status_code)
"
```

**解决方案**：
- macOS/Windows：检查 `.env` 中 `OLLAMA_HOST=host.docker.internal`
- Linux：使用 `OLLAMA_HOST=172.17.0.1` 或 `network_mode: host`

### 问题：内存不足

**症状**：容器被 OOM Kill

**解决**：

```yaml
# docker-compose.yml
deploy:
  resources:
    limits:
      memory: 1G  # 增加内存限制
```

### 问题：并发请求慢

**症状**：多个请求时响应变慢

**原因**：可能是 Ollama 的并发处理能力有限，而非本服务

**优化**：
- 本服务本身支持高并发，检查 Ollama 的性能
- 考虑增加 Ollama 的并发设置

---

## 生产环境建议

### 使用反向代理（Nginx/Caddy）

```nginx
server {
    listen 80;
    server_name ocr.local;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        
        # 长连接优化
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        
        # 超时设置（OCR 可能需要较长时间）
        proxy_read_timeout 120s;
        proxy_connect_timeout 120s;
    }
}
```

### 日志收集

```yaml
# docker-compose.yml
logging:
  driver: "fluentd"
  options:
    fluentd-address: localhost:24224
    tag: docker.ocr-service
```

### 监控

```bash
# 使用 Prometheus + Grafana 监控
docker run -d \
  --name prometheus \
  -v $(pwd)/prometheus.yml:/etc/prometheus/prometheus.yml \
  -p 9090:9090 \
  prom/prometheus
```

---

## 参考

- [Docker 网络文档](https://docs.docker.com/network/)
- [Ollama 部署指南](https://github.com/ollama/ollama/blob/main/docs/faq.md)
- [FastAPI 部署文档](https://fastapi.tiangolo.com/deployment/docker/)
