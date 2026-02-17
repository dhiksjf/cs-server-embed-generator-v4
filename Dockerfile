# ── Stage 1: Build React ──────────────────────────────────────────────────────
FROM node:18-alpine AS frontend-build

WORKDIR /app/frontend

COPY frontend/package.json ./
RUN npm install --legacy-peer-deps

COPY frontend/ ./
RUN npm run build

# ── Stage 2: Python + serve everything ───────────────────────────────────────
FROM python:3.11-slim

WORKDIR /app

# Python deps
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# Backend code
COPY backend/ ./backend/

# React build from stage 1
COPY --from=frontend-build /app/frontend/build ./frontend/build

# SQLite data dir
RUN mkdir -p /data

EXPOSE 8000

ENV DATA_DIR=/data

CMD ["uvicorn", "backend.server:app", "--host", "0.0.0.0", "--port", "8000"]
