# Switch to the full python image (more stable for system packages)
FROM python:3.11

# Update and install with a retry mechanism
RUN apt-get update && \
    apt-get install -y --fix-missing --no-install-recommends \
    tesseract-ocr \
    libtesseract-dev \
    libgl1 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the code
COPY . .

# Explicitly set the path for Tesseract just in case
ENV TESSDATA_PREFIX=/usr/share/tesseract-ocr/5/tessdata

# Start the application
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "10000"]