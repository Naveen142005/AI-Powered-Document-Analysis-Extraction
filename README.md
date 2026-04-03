# 📄 AI-Powered Document Analysis & Extraction API

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109.2-009688.svg)
![AI](https://img.shields.io/badge/AI-Llama_3.3_70B_(Groq)-orange.svg)
![OpenCV](https://img.shields.io/badge/OpenCV-Image_Processing-green.svg)

---

## 📌 Overview

An intelligent, production-ready REST API that extracts, analyzes, and summarizes content from documents such as PDFs, DOCX, and Images.

It combines OCR, image processing, and LLM intelligence to generate structured and highly accurate JSON outputs including:

- Summary  
- Named Entities  
- Sentiment Analysis  

---

## ✨ Features

- Supports PDF, DOCX, and Image files  
- Automatic OCR fallback for scanned documents  
- AI-powered structured JSON extraction  
- In-memory processing for high performance  
- High accuracy using OpenCV preprocessing + Tesseract  
- Secure API with API key authentication  

---

## 🏗️ Tech Stack

| Layer | Technology |
|------|-----------|
| Backend Framework | FastAPI |
| Language | Python 3.10+ |
| PDF Processing | PyMuPDF (fitz) |
| DOCX Processing | python-docx |
| OCR Engine | pytesseract |
| Image Processing | OpenCV (cv2) |
| AI Model | Llama 3.3 70B Versatile (Groq) |
| Validation | Pydantic |

---

## 🚀 Architecture & Strategy

### Smart OCR Fallback
Detects empty text from PDFs and automatically switches to OCR pipeline for scanned documents.

### OpenCV Image Enhancement
Grayscale conversion and adaptive thresholding improve OCR accuracy under poor lighting.

### Structured LLM Output
Enforces strict application/json response and eliminates fragile regex parsing with direct mapping to Pydantic schema.

### In-Memory Processing
Base64 decoding handled in RAM to avoid disk I/O and improve performance.

---

## 📂 Project Structure    
    ```
    ├── backend
    │   ├── src
    │   │   ├── api
    │   │   │   └── routes.py
    │   │   ├── core
    │   │   │   ├── config.py
    │   │   │   └── security.py
    │   │   ├── models
    │   │   │   └── schemas.py
    │   │   ├── services
    │   │   │   ├── analyzer.py
    │   │   │   └── extractor.py
    │   │   ├── utils
    │   │   │   └── preprocessor.py
    │   │   └── main.py
    │   └── .env.example
    ├── frontend
    │   ├── public
    │   │   ├── favicon.svg
    │   │   └── icons.svg
    │   ├── src
    │   │   ├── assets
    │   │   │   ├── hero.png
    │   │   │   ├── react.svg
    │   │   │   └── vite.svg
    │   │   ├── components
    │   │   │   ├── results
    │   │   │   │   ├── EntityList.jsx
    │   │   │   │   └── SummaryCard.jsx
    │   │   │   ├── ui
    │   │   │   │   ├── Alert.jsx
    │   │   │   │   └── Spinner.jsx
    │   │   │   └── upload
    │   │   │       └── FileUploader.jsx
    │   │   ├── App.css
    │   │   ├── App.jsx
    │   │   ├── index.css
    │   │   └── main.jsx
    │   ├── .gitignore
    │   ├── README.md
    │   ├── eslint.config.js
    │   ├── index.html
    │   ├── package-lock.json
    │   ├── package.json
    │   ├── postcss.config.js
    │   ├── tailwind.config.js
    │   └── vite.config.js
    ├── .gitignore
    └── README.md
```


---

## ⚙️ Setup Instructions

### 1. Clone Repository

```bash
    git clone https://github.com/Naveen142005/AI-Powered-Document-Analysis-Extraction.git
    cd AI-Powered-Document-Analysis-Extraction

2. Create Virtual Environment
    python -m venv venv
    source venv/bin/activate

3. Install Dependencies
    pip install -r requirements.txt

4. Install Tesseract OCR

    Ubuntu/Debian:

    sudo apt-get install tesseract-ocr

    macOS:

    brew install tesseract

    Windows:

    Download from UB Mannheim repository

5. Configure Environment Variables

    Create a .env file:

    API_KEY=sk_track2_987654321
    GROQ_API_KEY=your_groq_api_key

6. Run the Server
    uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
    🧪 API Usage
    Endpoint
    POST /api/document-analyze
    Headers
    Content-Type: application/json
    x-api-key: sk_track2_987654321
    Request Example
    curl -X POST http://localhost:8000/api/document-analyze \
    -H "Content-Type: application/json" \
    -H "x-api-key: sk_track2_987654321" \
    -d '{
        "fileName": "invoice.pdf",
        "fileType": "pdf",
        "fileBase64": "JVBERi0xLjQKJcfsj6IKNSAwIG9iago8PC..."
    }'
    Response Example
    {
    "status": "success",
    "fileName": "invoice.pdf",
    "summary": "This document is an invoice issued by ABC Pvt Ltd to Ravi Kumar on 10 March 2026 for an amount of ₹10,000.",
    "entities": {
        "names": ["Ravi Kumar"],
        "dates": ["10 March 2026"],
        "organizations": ["ABC Pvt Ltd"],
        "amounts": ["₹10,000"]
    },
    "sentiment": "Neutral"
    }

🔐 Authentication
    API requires a valid x-api-key. Unauthorized requests will be rejected.