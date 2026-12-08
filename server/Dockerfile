# Dashboard server (FastAPI, port 8000). Build context: repository root.
FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLBACKEND=Agg \
    MPLCONFIGDIR=/tmp/matplotlib \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# On 32-bit ARM (Raspberry Pi) PyPI has no wheels for pandas/numpy/matplotlib;
# piwheels has them, but they link against these system libraries.
ARG TARGETARCH
RUN if [ "$TARGETARCH" = "arm" ]; then \
        apt-get update && apt-get install -y --no-install-recommends \
            libopenblas0 libopenjp2-7 libtiff6 libxcb1 libfreetype6 libpng16-16 \
        && rm -rf /var/lib/apt/lists/*; \
    fi

WORKDIR /app
COPY server/requirements.txt .
RUN if [ "$TARGETARCH" = "arm" ]; then \
        export PIP_EXTRA_INDEX_URL=https://www.piwheels.org/simple PIP_ONLY_BINARY=:all:; \
    fi; \
    pip install -r requirements.txt

COPY server/ server/

# Runtime state lives in volumes: credentials/ (read-only), data/ (price CSVs, EV cache)
RUN mkdir -p data img credentials && chown 1000:1000 data img
EXPOSE 8000
HEALTHCHECK --interval=60s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/timing/', timeout=8)"
CMD ["python", "-m", "server.app"]
