# Stage 1: Builder
FROM python:3.11-slim AS builder
WORKDIR /build
COPY app/frontend/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Runtime (Non-Root)
FROM python:3.11-slim
WORKDIR /app
RUN useradd -m -u 1000 appuser
COPY --from=builder /install /usr/local
COPY app/frontend/ /app/
USER appuser
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]