FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/tmp \
    PYTEST_DISABLE_PLUGIN_AUTOLOAD=1

RUN pip install --no-cache-dir pytest==8.3.5

WORKDIR /workspace

# Enforce non-root execution (nobody:nogroup = 65534:65534)
USER 65534:65534
