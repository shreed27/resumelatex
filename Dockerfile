FROM python:3.12-slim

WORKDIR /app

RUN pip install uv

COPY pyproject.toml uv.lock ./
COPY python/intent-runtime ./python/intent-runtime
COPY python/intent-mcp ./python/intent-mcp
COPY python/skills ./python/skills
COPY schemas ./schemas

RUN uv sync --frozen

EXPOSE 8787

CMD ["uv", "run", "intent-runtime"]
