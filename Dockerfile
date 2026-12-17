# Hardened Production Container for SignalForge Kit v1.9.0
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SIGNALFORGE_HOST=0.0.0.0 \
    SIGNALFORGE_PORT=8400 \
    SIGNALFORGE_DATA_DIR=/app/data

RUN groupadd --gid 10001 signalforge \
    && useradd --uid 10001 --gid 10001 --shell /sbin/nologin --create-home signalforge

COPY pyproject.toml README.md LICENSE ./
COPY signalforge/ ./signalforge/
COPY examples/ ./examples/

RUN pip install --no-cache-dir -e . \
    && mkdir -p /app/data \
    && chown -R 10001:10001 /app

USER 10001:10001

EXPOSE 8400

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:' + __import__('os').environ.get('SIGNALFORGE_PORT', '8400') + '/healthz')" || exit 1

CMD ["python", "-m", "signalforge", "dev", "examples/finaudit-desk/app.py", "--host", "0.0.0.0", "--port", "8400"]
