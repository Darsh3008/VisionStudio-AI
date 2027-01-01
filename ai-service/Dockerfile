FROM python:3.11-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg tesseract-ocr fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app/ai-service
COPY ai-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
ARG OPTIONAL_AI=false
COPY ai-service/requirements-ai.txt .
RUN if [ "$OPTIONAL_AI" = "true" ]; then pip install --no-cache-dir -r requirements-ai.txt; fi
COPY ai-service/ .
COPY shared/ /app/shared/
RUN useradd -u 1000 -m studio
USER studio
EXPOSE 8000
CMD ["uvicorn","service:app","--host","0.0.0.0","--port","8000"]
