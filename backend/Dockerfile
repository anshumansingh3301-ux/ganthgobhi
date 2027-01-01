FROM python:3.11-slim-bookworm
ARG TORCH_CHANNEL=cpu
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 ffmpeg ca-certificates && rm -rf /var/lib/apt/lists/* && useradd --create-home --uid 10001 runner
COPY requirements.txt .
RUN pip install --no-cache-dir --no-deps --index-url https://download.pytorch.org/whl/${TORCH_CHANNEL} torch==2.10.0 && pip install --no-cache-dir -r requirements.txt && pip check
COPY backend/ backend/
COPY src/ src/
COPY config/ config/
COPY data/synthetic/ data/synthetic/
COPY models/ models/
COPY reports/ reports/
RUN mkdir -p .local .semantic_cache && chown -R runner:runner .local .semantic_cache
USER runner
CMD ["python","-m","uvicorn","backend.app.main:app","--host","0.0.0.0","--port","8000","--no-access-log","--no-proxy-headers","--workers","1"]
