# As imagens de base ficam presas pelo digest. A tag fica para leitura; o Dependabot (docker) propõe a troca dos dois juntos.
FROM python:3.13.18-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS base
RUN apt-get update \
 && apt-get install -y --no-install-recommends libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.13.15@sha256:9e1afff0fa28872489c48436636abdb8b81f1a7cb4ad2052e73cb28b834f0027 /uv /usr/local/bin/uv
# O uv usa o Python da imagem, não baixa outro e não deixa cache na camada.
ENV UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1
WORKDIR /app
COPY pyproject.toml uv.lock ./

FROM base AS test
RUN uv sync --frozen --group dev
COPY src ./src
COPY assets ./assets
COPY tests ./tests
COPY scripts ./scripts
COPY contract ./contract
# PDF_SHARED_SECRET não fica na imagem: o scripts/verificar e o CI passam um valor sorteado com `docker run -e`.
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src
CMD ["python", "-m", "pytest", "-q", "/app/tests"]

FROM base AS runtime
RUN uv sync --frozen --no-dev
COPY src ./src
COPY assets ./assets
# O usuário `pdf` não tem pasta pessoal: o cache do Fontconfig vai para /tmp, a única pasta gravável.
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src XDG_CACHE_HOME=/tmp/.cache
RUN useradd -r -u 10001 pdf
USER 10001
EXPOSE 4312
# Teste de vida com o urllib do Python: a imagem slim não tem curl.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:4312/healthz', timeout=4).status == 200 else 1)"]
# --no-server-header: a resposta não diz que o servidor é o uvicorn.
CMD ["uvicorn", "evo_pdf.main:app", "--host", "0.0.0.0", "--port", "4312", "--no-server-header"]
