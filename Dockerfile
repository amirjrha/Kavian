FROM python:3.13-slim-bookworm
LABEL org.opencontainers.image.title="Kavian Panel" org.opencontainers.image.authors="AmirJRH" org.opencontainers.image.licenses="AGPL-3.0-only" org.opencontainers.image.version="2.0.0"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 KAVIAN_HOME=/state
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --disable-pip-version-check --only-binary=:all: -r requirements.txt && pip check && mkdir -p /state && chown 10001:10001 /state
COPY --chown=10001:10001 kavian/ kavian/
COPY --chown=10001:10001 web/ web/
COPY LICENSE NOTICE.md ./
USER 10001:10001
HEALTHCHECK --interval=30s --timeout=5s --start-period=25s CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.getenv('KAVIAN_PORT','8292')+'/ready',timeout=3)"
CMD ["python", "-m", "kavian.server"]
