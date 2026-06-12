# Stage 1: Builder
FROM python:3.11-slim AS builder

WORKDIR /app

# Khai báo môi trường để builder không báo lỗi
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Cài đặt gcc cho các dependencies nếu cần
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc python3-dev libc6-dev && \
    rm -rf /var/lib/apt/lists/*

# Cài requirements trước để cache layer Docker
COPY requirements.txt .
RUN pip wheel --no-cache-dir --no-deps --wheel-dir /app/wheels -r requirements.txt


# Stage 2: Runtime
FROM python:3.11-slim AS runtime

WORKDIR /app

# Tạo non-root user (Best practice security)
RUN addgroup --system appgroup && adduser --system --group appuser

# Cài đặt các thư viện từ builder
COPY --from=builder /app/wheels /wheels
COPY --from=builder /app/requirements.txt .
RUN pip install --no-cache /wheels/*

# Chép code và đổi quyền cho non-root user
COPY --chown=appuser:appgroup ./app /app/app
# Chép utils cho mock_llm (theo yêu cầu bài lab có mock_llm nằm ngoài my-production-agent)
COPY --chown=appuser:appgroup ./utils /app/utils

USER appuser

# Healthcheck để docker/container orchestration quản lý
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:${PORT:-8000}/health || exit 1

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
