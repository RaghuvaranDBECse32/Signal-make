# Build the Next.js application separately so runtime image stays lean.
FROM node:22-bookworm-slim AS web-build
WORKDIR /build/web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
ENV NEXT_TELEMETRY_DISABLED=1
ENV SIGNAL_STATIC_EXPORT=1
ENV NEXT_PUBLIC_DASHBOARD_URL=/dashboard/
RUN npm run build

# One Render Free web service: Nginx + Next.js + FastAPI + Streamlit + SQLite.
FROM python:3.11-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    NEXT_TELEMETRY_DISABLED=1 \
    SIGNAL_ENV=production \
    SIGNAL_DATABASE_URL=sqlite:////app/var/signal.db \
    SIGNAL_ALLOWED_ORIGINS=https://signal-2-0.onrender.com \
    SIGNAL_TRUST_PROXY=true \
    SIGNAL_ROOT_PATH=/backend \
    SIGNAL_API_URL=http://127.0.0.1:8000 \
    SIGNAL_WEB_URL=https://signal-2-0.onrender.com \
    BACKEND_URL=http://127.0.0.1:8000 \
    NEXT_PUBLIC_DASHBOARD_URL=/dashboard/ \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

RUN apt-get update && apt-get install -y --no-install-recommends \
      nginx supervisor gettext-base ca-certificates curl libstdc++6 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY backend/requirements.txt /app/backend-requirements.txt
COPY dashboard/requirements.txt /app/dashboard-requirements.txt
RUN pip install --no-cache-dir -r /app/backend-requirements.txt -r /app/dashboard-requirements.txt

COPY backend/ /app/backend/
COPY dashboard/ /app/dashboard/
COPY --from=web-build /build/web/out/ /app/web-static/
COPY deploy/ /app/deploy/

RUN useradd --system --create-home --home-dir /home/signal signal \
    && mkdir -p /app/var /tmp/nginx/client_body /tmp/nginx/proxy /tmp/nginx/fastcgi /tmp/nginx/uwsgi /tmp/nginx/scgi \
    && chown -R signal:signal /app /home/signal /tmp/nginx \
    && chmod +x /app/deploy/start.py

USER signal
EXPOSE 10000
CMD ["python", "/app/deploy/start.py"]
