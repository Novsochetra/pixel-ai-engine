FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/uv

ENV PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app

# Pillow installs in its own layer, so changing the editor rebuilds only the last steps.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
RUN uv sync --frozen --no-dev

RUN useradd --system pixelize
USER pixelize

# Railway names the port in PORT; the password comes in PIXELIZE_PASSWORD, never in the image.
CMD ["sh", "-c", "exec .venv/bin/pixelize-app --no-browser --host 0.0.0.0 --port \"${PORT:-8791}\""]
