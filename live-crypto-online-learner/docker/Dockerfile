FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md /app/
RUN pip install -U pip && pip install -e .

COPY src /app/src

EXPOSE 8501
CMD ["streamlit", "run", "src/app/dashboard.py", "--server.address=0.0.0.0"]
