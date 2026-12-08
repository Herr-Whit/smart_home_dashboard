# EV service (port 3000): car state via hyundai_kia_connect_api.
# The library needs Python >= 3.13.
FROM python:3.13-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

ARG TARGETARCH
WORKDIR /app
COPY requirements.txt .
# piwheels provides prebuilt wheels for 32-bit ARM (Raspberry Pi)
RUN if [ "$TARGETARCH" = "arm" ]; then export PIP_EXTRA_INDEX_URL=https://www.piwheels.org/simple; fi; \
    pip install -r requirements.txt
COPY app.py .

EXPOSE 3000
HEALTHCHECK --interval=60s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:3000/health', timeout=4)"
CMD ["python", "app.py"]
