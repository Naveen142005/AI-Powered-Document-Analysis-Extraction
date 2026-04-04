# 📄 AI-Powered Document Analysis & Extraction API

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109.2-009688.svg)
![AI](<https://img.shields.io/badge/AI-Llama_3.3_70B_(Groq)-orange.svg>)
![OpenCV](https://img.shields.io/badge/OpenCV-Image_Processing-green.svg)

---

## 📌 Overview

A **production-ready REST API** that extracts, analyzes, and summarizes content from documents such as **PDFs, DOCX, and Images**.

It combines:

- OCR (Optical Character Recognition)
- Image preprocessing
- LLM-powered intelligence

to generate **structured, high-accuracy JSON output**, including:

- Summary
- Named Entities
- Sentiment Analysis

---

## ✨ Features

- 📄 Multi-format support: PDF, DOCX, Images
- 🔍 Smart OCR fallback for scanned documents
- 🤖 AI-powered structured JSON extraction
- ⚡ In-memory processing (no disk I/O)
- 🎯 High OCR accuracy with OpenCV preprocessing
- 🔐 Secure API with API key authentication

---

## 🏗️ Tech Stack

| Layer             | Technology           |
| ----------------- | -------------------- |
| Backend Framework | FastAPI              |
| Language          | Python 3.10+         |
| PDF Processing    | PyMuPDF (fitz)       |
| DOCX Processing   | python-docx          |
| OCR Engine        | pytesseract          |
| Image Processing  | OpenCV (cv2)         |
| AI Model          | Llama 3.3 70B (Groq) |
| Validation        | Pydantic             |

---

## 🚀 Architecture & Strategy

### 🧠 Smart OCR Fallback

Automatically detects empty text in PDFs and switches to OCR for scanned documents.

### 🖼️ OpenCV Image Enhancement

Applies:

- Grayscale conversion
- Adaptive thresholding

to improve OCR accuracy under poor conditions.

### 📦 Structured LLM Output

- Enforces strict `application/json` responses
- Eliminates fragile regex parsing
- Maps directly to Pydantic schemas

### ⚡ In-Memory Processing

Handles Base64 decoding fully in RAM → faster + scalable.

---

## 📂 Project Structure

```bash
AI-Powered-Document-Analysis-Extraction/
│
├── backend/
│   ├── src/
│   │   ├── api/
│   │   │   └── routes.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   └── security.py
│   │   ├── models/
│   │   │   └── schemas.py
│   │   ├── services/
│   │   │   ├── analyzer.py
│   │   │   └── extractor.py
│   │   ├── utils/
│   │   │   └── preprocessor.py
│   │   └── main.py
│   └── .env.example
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   │   ├── results/
│   │   │   ├── ui/
│   │   │   └── upload/
│   │   ├── assets/
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
│
├── .gitignore
└── README.md
```

---

## ⚙️ Setup Instructions

### 1️⃣ Clone Repository

```bash
git clone https://github.com/Naveen142005/AI-Powered-Document-Analysis-Extraction.git
cd AI-Powered-Document-Analysis-Extraction
```

### 2️⃣ Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate   # Linux/macOS
venv\Scripts\activate      # Windows
```

### 3️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

### 4️⃣ Install Tesseract OCR

**Ubuntu/Debian**

```bash
sudo apt-get install tesseract-ocr
```

**macOS**

```bash
brew install tesseract
```

**Windows**

- Download from UB Mannheim repository

### 5️⃣ Configure Environment Variables

Create a `.env` file:

```env
API_KEY=sk_track2_987654321
GROQ_API_KEY=your_groq_api_key
```

### 6️⃣ Run the Server

```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

---

## 🧪 API Usage

### 📍 Endpoint

POST /api/document-analyze

### 📨 Headers

Content-Type: application/json  
x-api-key: sk_track2_987654321

### 📤 Request Example

```bash
curl -X POST http://localhost:8000/api/document-analyze \
-H "Content-Type: application/json" \
-H "x-api-key: sk_track2_987654321" \
-d '{
  "fileName": "invoice.pdf",
  "fileType": "pdf",
  "fileBase64": "JVBERi0xLjQKJcfsj6IKNSAwIG9iago8PC..."
}'
```

### 📥 Response Example

```json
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
```

---

## 🔐 Authentication

- All requests require a valid `x-api-key`
- Unauthorized requests return **401 Unauthorized**

---

## AI Tools Used

- **Llama 3.3 70B (Groq)**: For advanced document understanding and structured JSON output.
- **Gemini and claude**: For development.

---
