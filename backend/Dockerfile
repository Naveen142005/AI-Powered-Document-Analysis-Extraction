# Use Python 3.11
FROM python:3.11-slim

# Install system dependencies with extra stability flags
RUN apt-get update --fix-missing && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    libtesseract-dev \
    libgl1-mesa-glx \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Set the working directory
WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the backend code
COPY . .

# Start the application
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "10000"]