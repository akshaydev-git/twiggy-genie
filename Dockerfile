FROM node:24-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN npm install -g pnpm@11.25.0 && pnpm install --ignore-scripts --frozen-lockfile
COPY frontend/ ./
RUN pnpm run build

FROM python:3.14-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend ./backend
COPY --from=web /web/dist ./frontend/dist
COPY frontend/index.html ./frontend/index.html
RUN python -m backend.catalogue
EXPOSE 8000
CMD ["sh","-c","export INTERNAL_URL=http://127.0.0.1:${PORT:-8000}; python -m backend.seed && exec uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
