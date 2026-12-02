FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY signal_core ./signal_core
COPY api ./api
COPY data ./data
RUN useradd -m signal && mkdir -p /app/var && chown -R signal /app
USER signal
ENV SIGNAL_DATABASE_URL=sqlite:////app/var/signal.db
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request as u; u.urlopen('http://localhost:8000/healthz')"
CMD ["sh", "-c", "uvicorn api.asgi:app --host 0.0.0.0 --port ${PORT:-8000}"]
