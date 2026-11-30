# Build the frontend on Render; Node is not needed in the running server.
FROM node:22-bookworm-slim AS frontend
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CIPHERLAB_DB=/tmp/cipherlab/cipherlab.sqlite3
WORKDIR /app
COPY backend/requirements.txt ./backend/requirements.txt
COPY deployment/requirements.txt ./deployment/requirements.txt
RUN pip install --no-cache-dir -r deployment/requirements.txt
COPY backend/ ./backend/
COPY deployment/wsgi.py ./deployment/wsgi.py
COPY --from=frontend /build/frontend/dist ./frontend/dist
RUN useradd --create-home --uid 10001 cipherlab \
    && mkdir -p /app/backend/instance \
    && chown cipherlab:cipherlab /app/backend/instance
USER cipherlab
EXPOSE 10000
# One worker keeps the existing in-memory classroom rooms in one process.
CMD ["sh", "-c", "exec gunicorn --bind \"0.0.0.0:${PORT:-10000}\" --workers 1 --threads 1 --timeout 60 --access-logfile - --error-logfile - 'deployment.wsgi:create_app()'"]
