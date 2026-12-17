FROM python:3.13-slim-trixie AS base
RUN apt-get update \
 && apt-get install -y --no-install-recommends libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /usr/local/bin/uv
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
# Este valor serve só para teste e não protege nada. Em execução real, a variável vem do ambiente.
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src PDF_SHARED_SECRET=troque-no-ambiente-de-teste-com-32-bytes-ou-mais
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
CMD ["uvicorn", "evo_pdf.main:app", "--host", "0.0.0.0", "--port", "4312"]
