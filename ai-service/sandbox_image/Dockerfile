# Image sandbox chạy unit test Python do LLM sinh ra.
# Build: docker build -t sic-sandbox-python:latest ai-service/sandbox_image
# AI Service chạy image này với --network none, --read-only, giới hạn RAM/CPU/số tiến trình.
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN pip install "pytest>=8,<9"
COPY runner.py /opt/sic/runner.py
USER 65534:65534
WORKDIR /tmp
ENTRYPOINT ["python", "-I", "/opt/sic/runner.py"]
