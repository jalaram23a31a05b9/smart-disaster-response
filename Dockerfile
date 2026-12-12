FROM node:24-bookworm-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci --no-fund --no-audit
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt ./backend/
RUN pip install --no-cache-dir -r backend/requirements.txt && useradd -m relay
COPY backend/ ./backend/
COPY db/ ./db/
COPY --from=ui /ui/dist ./frontend/dist/
USER relay
EXPOSE 8000
CMD ["sh", "-c", "python -m backend.seed && exec uvicorn backend.main:app --host 0.0.0.0 --port 8000"]
