# syntax=docker/dockerfile:1
FROM python:3.12-alpine

LABEL org.opencontainers.image.title="surge-probe" \
      org.opencontainers.image.description="Bodyless HTTP endpoint for proxy latency tests" \
      org.opencontainers.image.source="https://github.com/HoseaDev/surge-probe" \
      org.opencontainers.image.licenses="MIT"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    PROBE_PORT=8080

WORKDIR /app
COPY src/ ./src/

USER nobody
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget -q --spider "http://127.0.0.1:${PROBE_PORT}/" || exit 1

STOPSIGNAL SIGTERM
ENTRYPOINT ["python", "-m", "surge_probe"]
