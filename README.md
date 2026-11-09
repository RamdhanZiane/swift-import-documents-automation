# SWIFT Document Compliance Automation

A web application that automates the compliance checking of trade finance documents against SWIFT MT700 (Documentary Credit / Letter of Credit) requirements.

## What It Does

This application helps banks and trade finance teams verify that documents submitted for a Letter of Credit comply with the requirements specified in the SWIFT MT700 message.

### Key Features

- **SWIFT MT700 Parsing**: Extracts required documents from field `:46A:` and context information (applicant, beneficiary, amounts, ports, goods) from other fields
- **PDF Text Extraction**: Uses multiple methods (pdfplumber, pypdf) with PaddleOCR fallback for scanned documents
- **Two-Level Compliance Check**:
  - **Quantitative Check**: Verifies all required documents are present
  - **Qualitative Check**: Validates document content matches SWIFT context (L/C reference, parties, amounts, ports, etc.)
- **OCR Logging**: Saves extraction results to markdown files for audit trail

## Prerequisites

- Python 3.10+
- Node.js 18+

## Quick Start

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv ../venv

# Activate virtual environment
# Windows (Git Bash):
source ../venv/Scripts/activate
# Windows (CMD):
..\venv\Scripts\activate
# Linux/Mac:
source ../venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the server
python -m uvicorn main:app --reload --port 8000
```

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

### 3. Access the Application

Open http://localhost:5173 in your browser.

## How to Use

1. **Upload SWIFT Requirement** (Step 1): Upload the PDF containing the SWIFT MT700 documentary credit
2. **Upload Client Documents** (Step 2): Upload the documents submitted by the client (invoices, bills of lading, certificates, etc.)
3. **Select OCR Mode**: Choose "Simple" for fast text extraction or "Advanced" for PaddleOCR on all pages (better for scanned docs)
4. **Run Analysis** (Step 3): Click to start the compliance check
5. **View Report** (Step 4): Review the compliance results showing:
   - SWIFT details (reference, parties, amount)
   - Required documents from `:46A:` field
   - Matched/missing/unmatched documents
   - Content verification results with discrepancies

## Project Structure

```
├── backend/
│   ├── main.py              # FastAPI application
│   ├── models.py            # Pydantic data models
│   ├── pdf_processor.py     # PDF text extraction
│   ├── swift_parser.py      # SWIFT MT700 parser & compliance engine
│   └── logs/                # OCR results saved here
├── frontend/
│   ├── src/
│   │   ├── App.jsx          # Main application
│   │   └── components/
│   │       ├── UploadZone.jsx
│   │       ├── PipelineVisualizer.jsx
│   │       └── ComplianceReport.jsx
└── venv/                    # Python virtual environment
```

## Supported Document Types

- Commercial Invoice
- Bill of Lading
- Certificate of Origin
- Packing List
- Certificate of Analysis
- Phytosanitary Certificate
- Certificate of Conformity
- Sanitary Certificate
- Insurance Certificate
- Beneficiary Attestation

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/upload/swift` | POST | Upload SWIFT requirement PDF |
| `/upload/documents/{job_id}` | POST | Upload client documents |
| `/analyze/{job_id}?ocr_mode=simple\|advanced` | POST | Start compliance analysis |
| `/status/{job_id}` | GET | Check job status |
| `/report/{job_id}` | GET | Get compliance report |
