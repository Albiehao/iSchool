#!/bin/sh
# ==============================================================
# iSchool backend 启动脚本
#
# rclone 挂载改由 Python 应用层管理（app/services/webdav_service.py）：
#   - FastAPI startup event 会读 webdav_sources 表，逐个挂到 /videos/<name>
#   - shutdown event 会卸载所有挂载点
# 本脚本只负责：
#   - 建立挂载根目录
#   - 收到 SIGTERM 时兜底卸载 /videos/* 下的所有子挂载
#   - exec uvicorn（tini 管主进程）
# ==============================================================
set -e

MOUNT_ROOT="${ISCHOOL_VIDEO_DIR:-/videos}"
mkdir -p "$MOUNT_ROOT"

cleanup() {
    echo "[entrypoint] shutting down, cleaning up FUSE mounts under $MOUNT_ROOT"
    if [ -d "$MOUNT_ROOT" ]; then
        for mp in "$MOUNT_ROOT"/*; do
            [ -d "$mp" ] || continue
            fusermount -u "$mp" 2>/dev/null || fusermount3 -u "$mp" 2>/dev/null || umount "$mp" 2>/dev/null || true
        done
    fi
}
trap cleanup TERM INT

echo "[entrypoint] starting uvicorn: $*"
exec "$@"
