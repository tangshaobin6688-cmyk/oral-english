# 前端构建
FROM node:20-alpine AS web-builder
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 后端运行（同时托管前端静态文件）
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY --from=web-builder /web/dist /srv/www
RUN mkdir -p /data
ENV FRONTEND_DIST=/srv/www \
    DATABASE_PATH=/data/oral_english.db \
    PORT=8000
EXPOSE 8000
# PORT 可由运行环境覆盖：docker compose 默认 8000，HF Spaces 设 7860。
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --workers 1"]
