# Stage 1: build the web files. Nothing from this stage but dist/ reaches production.
FROM node:22-slim AS web
WORKDIR /web
COPY web/package*.json ./
RUN npm install --no-audit --no-fund
COPY web/ ./
RUN npm run build

# Stage 2: the small runtime image.
FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
COPY scripts/ scripts/
COPY data/ data/
COPY deploy/start.sh deploy/start.sh
COPY --from=web /web/dist web/dist
# Run as an ordinary user, never as root. Only var/ is writable.
RUN useradd --create-home --uid 10001 appuser && mkdir var && chown appuser var
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c \
  "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/readyz')"
CMD ["sh", "deploy/start.sh"]
