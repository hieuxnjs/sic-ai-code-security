# AI Service: FastAPI + tree-sitter + Semgrep + UniXcoder (CPU)
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv/ai-service

# torch bản CPU (nhẹ hơn nhiều so với bản CUDA)
RUN pip install --index-url https://download.pytorch.org/whl/cpu "torch>=2.1,<3.0"
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app
COPY rules ./rules

# Docker CLI để AI Service điều khiển container sandbox (qua Docker socket của host, xem docker-compose.yml)
COPY --from=docker:27-cli /usr/local/bin/docker /usr/local/bin/docker

# Checkpoint được mount vào /models (xem docker-compose.yml)
ENV MODEL_CHECKPOINT_DIR=/models SEMGREP_CONFIG=/srv/ai-service/rules HOME=/tmp
RUN useradd --create-home sic
USER sic

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
