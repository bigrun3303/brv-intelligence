# BRV Intelligence — Multi-stage Dockerfile
# Build: docker build -t brv-intelligence .
FROM python:3.12-slim AS base

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl dnsutils ca-certificates git golang-go \
    && rm -rf /var/lib/apt/lists/*

# ═══════════ Stage: venv-crawler ═══════════
FROM base AS venv-crawler
COPY phase-2/website-crawler/requirements.txt /tmp/req.txt
RUN python3 -m venv /venv/crawler && \
    /venv/crawler/bin/pip install --no-cache-dir -r /tmp/req.txt

# ═══════════ Stage: venv-mx ═══════════
FROM base AS venv-mx
COPY phase-2/mx-check/requirements.txt /tmp/req.txt
RUN python3 -m venv /venv/mx && \
    /venv/mx/bin/pip install --no-cache-dir -r /tmp/req.txt

# ═══════════ Stage: venv-holehe ═══════════
FROM base AS venv-holehe
COPY phase-2/holehe-adapter/requirements.txt /tmp/req.txt
RUN python3 -m venv /venv/holehe && \
    /venv/holehe/bin/pip install --no-cache-dir -r /tmp/req.txt

# ═══════════ Stage: venv-phone ═══════════
FROM base AS venv-phone
COPY phase-2/phone-validator/requirements.txt /tmp/req.txt
RUN python3 -m venv /venv/phone && \
    /venv/phone/bin/pip install --no-cache-dir -r /tmp/req.txt

# ═══════════ Final Image ═══════════
FROM base AS final

# Copy pre-built venvs
COPY --from=venv-crawler /venv/crawler /venv/crawler
COPY --from=venv-mx /venv/mx /venv/mx
COPY --from=venv-holehe /venv/holehe /venv/holehe
COPY --from=venv-phone /venv/phone /venv/phone

# Install KEEP tools globally
RUN pip install --no-cache-dir theHarvester holehe requests && \
    pip install --no-cache-dir uv

# PhoneInfoga binary
RUN curl -sL https://github.com/sundowndev/phoneinfoga/releases/download/v2.12.1/phoneinfoga_Linux_x86_64.tar.gz \
    | tar xz -C /usr/local/bin/ && chmod +x /usr/local/bin/phoneinfoga

# Copy project code
COPY . /app
WORKDIR /app

# Entrypoint
COPY scripts/docker-entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8502 8503
ENTRYPOINT ["/entrypoint.sh"]
