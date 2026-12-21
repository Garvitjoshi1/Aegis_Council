FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
RUN useradd -m aegis && chown -R aegis /app
USER aegis
ENV AEGIS_AUDIT_DB=/app/aegis_audit.db
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/v1/health')"
CMD ["uvicorn", "aegis.main:app", "--host", "0.0.0.0", "--port", "8000"]
