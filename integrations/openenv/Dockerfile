FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 GRADIO_ANALYTICS_ENABLED=False HF_HUB_DISABLE_TELEMETRY=1 ENABLE_WEB_INTERFACE=false
WORKDIR /app
RUN python -m pip install --no-cache-dir "openenv==1.0.0" && useradd -m -d /runner -u 1000 runner
COPY . .
RUN python -m pip install --no-cache-dir --no-deps .
USER runner
ENV HOME=/runner
EXPOSE 8000
CMD ["python", "-m", "workgrade_orders.server.app"]
