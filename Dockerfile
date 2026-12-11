FROM python:3.15-alpine3.25 AS build
COPY --from=ghcr.io/astral-sh/uv:0.13.14 /uv /bin/uv
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0 UV_NO_CACHE=1
WORKDIR /opt/exporter
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

# Drop what is never used at runtime from the base image
FROM python:3.15-alpine3.25 AS runtime
RUN cd /usr/local/lib/python3.15 \
    && rm -rf site-packages/pip* ensurepip idlelib tkinter turtledemo turtle.py pydoc_data \
              config-* lib-dynload/_tkinter* /usr/local/bin/pip* /usr/local/bin/idle* /usr/local/include \
    && find /usr/local -depth -name __pycache__ -exec rm -rf {} +

# Copy into an empty image: files removed above would otherwise stay in the base layers
FROM scratch
COPY --from=runtime / /
ENV PYTHONUNBUFFERED=1 PATH="/opt/exporter/.venv/bin:/usr/local/bin:/usr/bin:/bin"
WORKDIR /opt/exporter
COPY --from=build /opt/exporter/.venv .venv
COPY src src
USER nobody
CMD ["python", "-m", "src.exporter"]
