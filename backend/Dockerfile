# syntax=docker/dockerfile:1

# ==============================================================
# iSchool 后端镜像
# 基础：python 3.11-slim + ffmpeg（视频元数据/缩略图/截图必备）
# ==============================================================
FROM python:3.11-slim AS runtime

# 安装 ffmpeg（同时提供 ffprobe）、rclone（WebDAV 挂载）、fuse3（rclone mount 依赖），并清理 apt 缓存
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg tini rclone fuse3 ca-certificates libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /backend

# 依赖层：先只复制 requirements.txt，命中 Docker 层缓存
COPY requirements.txt ./
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# 复制业务代码
COPY app ./app
COPY ischool_cli.py ischool_mcp.json ./
COPY tests ./tests

# 复制启动脚本（rclone mount + uvicorn）
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# 数据目录（SQLite / 缩略图 / 截图）挂载点
ENV ISCHOOL_DATA_DIR=/data \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN mkdir -p /data/thumbnails /data/screenshots /data/transcoded

EXPOSE 8000

# 健康检查（利用 /health 端点）
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request,sys; \
                   sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).status==200 else 1)" \
    || exit 1

# 用 tini 做 PID 1，正确转发信号；entrypoint.sh 负责建立挂载根目录并兜底清理 FUSE 挂载，然后 exec uvicorn
ENTRYPOINT ["/usr/bin/tini", "--", "/entrypoint.sh"]
# WebDAV/FUSE mounts are owned by in-process state, so multiple workers would
# race to mount the same paths. Scale with separate mount ownership first.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--proxy-headers", "--forwarded-allow-ips=*"]
