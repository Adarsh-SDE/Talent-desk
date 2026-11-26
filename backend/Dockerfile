# syntax=docker/dockerfile:1

FROM python:3.12-slim AS builder
WORKDIR /build
ENV PYTHONPATH=/install/lib/python3.12/site-packages
COPY pyproject.toml ./
RUN python -c "import tomllib; d=tomllib.load(open('pyproject.toml','rb')); print('\n'.join(d['project']['dependencies']))" > /tmp/deps.txt \
 && pip install --no-cache-dir --prefix=/install -r /tmp/deps.txt

# Pre-download the ONNX embedding model so containers never fetch it at runtime.
FROM builder AS model-cache
ARG EMBED_MODEL=BAAI/bge-small-en-v1.5
RUN python -c "from fastembed import TextEmbedding; TextEmbedding(model_name='${EMBED_MODEL}', cache_dir='/opt/fastembed-cache')"

# Test/lint image only: dev dependencies never enter the api/worker runtime stage.
FROM builder AS dev
RUN python -c "import tomllib; d=tomllib.load(open('pyproject.toml','rb')); print('\n'.join(d['project']['optional-dependencies']['dev']))" > /tmp/devdeps.txt \
 && pip install --no-cache-dir --prefix=/install -r /tmp/devdeps.txt
ENV PYTHONPATH=/app:/install/lib/python3.12/site-packages
ENV PATH=/install/bin:$PATH
WORKDIR /app
COPY app ./app
COPY tests ./tests
COPY scripts ./scripts
COPY evals ./evals
COPY alembic ./alembic
COPY alembic.ini pyproject.toml ./
CMD ["pytest"]

FROM python:3.12-slim AS runtime
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app:/install/lib/python3.12/site-packages \
    PATH=/install/bin:$PATH \
    FASTEMBED_CACHE_PATH=/opt/fastembed-cache \
    UPLOAD_DIR=/app/uploads

RUN useradd --create-home --uid 10001 appuser \
 && mkdir -p /app/uploads /opt/fastembed-cache \
 && chown -R appuser:appuser /app /opt/fastembed-cache

COPY --from=builder --chown=appuser:appuser /install /install
COPY --from=model-cache --chown=appuser:appuser /opt/fastembed-cache /opt/fastembed-cache
COPY --chown=appuser:appuser app ./app
COPY --chown=appuser:appuser alembic ./alembic
COPY --chown=appuser:appuser alembic.ini ./alembic.ini
COPY --chown=appuser:appuser pyproject.toml README.md ./

USER appuser
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
