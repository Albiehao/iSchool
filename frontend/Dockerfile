# syntax=docker/dockerfile:1

# ==============================================================
# iSchool 前端镜像
# 阶段1：Node 20 构建 Vite 产物
# 阶段2：Nginx 托管静态资源 + 反向代理后端 API
# ==============================================================

# --------- Stage 1: build ---------
FROM node:20-alpine AS builder

WORKDIR /app

# 先复制包管理文件命中缓存
COPY package.json package-lock.json ./
RUN npm install --no-audit --no-fund

# 复制源码并构建（vue-tsc && vite build）
COPY . .
RUN npm run build

# --------- Stage 2: serve ---------
FROM nginx:1.27-alpine AS runtime

# 移除默认 conf，写入自定义配置
RUN rm -f /etc/nginx/conf.d/default.conf

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80 443

# 简易健康检查
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -qO- http://127.0.0.1/ >/dev/null 2>&1 || exit 1

CMD ["nginx", "-g", "daemon off;"]
