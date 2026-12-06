FROM mcr.microsoft.com/playwright/python:v1.49.1-noble

WORKDIR /app

# Install Node.js (for Lighthouse) and PostgreSQL dev headers
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq-dev \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && npm install -g lighthouse \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
