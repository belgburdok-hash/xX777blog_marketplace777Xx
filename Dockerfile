FROM python:3.14-slim
WORKDIR /app
RUN pip install --no-cache-dir uv==0.14.0
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY src src
WORKDIR /app/src
RUN useradd -m blog && mkdir -p media staticfiles && chown -R blog:blog media staticfiles
USER blog
CMD ["gunicorn","config.wsgi","--bind","0.0.0.0:8000","--timeout","160","--threads","4"]
