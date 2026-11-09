"""
PDF Processing utilities for extracting text from documents.
Supports both text-based PDFs and scanned image PDFs (via OCR).
Uses PaddleOCR for superior table and invoice recognition.
"""
import io
import re
import os
import tempfile
from typing import List, Dict, Tuple
import pdfplumber
from pypdf import PdfReader
from PIL import Image
import numpy as np

# Suppress PaddleOCR verbose logging
os.environ["PADDLEOCR_LOGGING_LEVEL"] = "WARNING"

# Initialize PaddleOCR lazily to avoid slow startup
_paddle_ocr = None

def get_paddle_ocr():
    """Lazy initialization of PaddleOCR to avoid slow import on startup."""
    global _paddle_ocr
    if _paddle_ocr is None:
        from paddleocr import PaddleOCR
        # use_angle_cls=True for rotated text, lang='en' for English
        # Note: PaddleOCR 3.x uses different parameter names
        _paddle_ocr = PaddleOCR(
            use_angle_cls=True,
            lang='en'
        )
    return _paddle_ocr


class PDFProcessor:
    """Handles PDF text extraction with fallback to OCR for scanned documents."""

    # Common SWIFT/banking requirement keywords to look for
    REQUIREMENT_KEYWORDS = [
        "beneficiary", "sender", "amount", "currency", "date", "reference",
        "account", "bank", "swift", "bic", "iban", "signature", "authorized",
        "stamp", "seal", "invoice", "bill of lading", "commercial invoice",
        "packing list", "certificate of origin", "insurance", "transport",
        "shipping", "consignee", "notify party", "port", "vessel", "container"
    ]

    @staticmethod
    def extract_text_with_paddleocr(file_content: bytes) -> str:
        """
        Extract text from PDF using PaddleOCR.
        Best for scanned documents, invoices, and tables.
        """
        text_parts = []

        try:
            ocr = get_paddle_ocr()

            # Convert PDF pages to images
            with pdfplumber.open(io.BytesIO(file_content)) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    # Convert page to image
                    img = page.to_image(resolution=200)

                    # Save to temp file for PaddleOCR
                    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                        img.save(tmp.name)
                        tmp_path = tmp.name

                    try:
                        # Run PaddleOCR on the image
                        # PaddleOCR 3.x uses predict() method instead of ocr()
                        result = ocr.predict(tmp_path)

                        if result and len(result) > 0:
                            # Extract text from OCR results
                            page_texts = []
                            # PaddleOCR 3.x returns results in a different format
                            for item in result:
                                if hasattr(item, 'rec_texts'):
                                    # New format: item has rec_texts attribute
                                    page_texts.extend(item.rec_texts)
                                elif isinstance(item, dict) and 'rec_texts' in item:
                                    page_texts.extend(item['rec_texts'])
                                elif isinstance(item, list):
                                    # Old format compatibility
                                    for line in item:
                                        if line and len(line) >= 2:
                                            text = line[1][0] if isinstance(line[1], (list, tuple)) else line[1]
                                            page_texts.append(str(text))

                            if page_texts:
                                text_parts.append(f"--- Page {page_num + 1} ---\n" + "\n".join(page_texts))
                    finally:
                        # Clean up temp file
                        if os.path.exists(tmp_path):
                            os.unlink(tmp_path)

        except Exception as e:
            print(f"PaddleOCR failed: {e}")
            import traceback
            traceback.print_exc()

        return "\n\n".join(text_parts)

    @staticmethod
    def extract_tables_with_paddleocr(file_content: bytes) -> List[Dict]:
        """
        Extract tables from PDF using PaddleOCR's table recognition.
        Returns a list of tables with their content.
        """
        tables = []

        try:
            ocr = get_paddle_ocr()

            with pdfplumber.open(io.BytesIO(file_content)) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    # First try pdfplumber's native table extraction
                    page_tables = page.extract_tables()

                    if page_tables:
                        for table_idx, table in enumerate(page_tables):
                            if table:
                                tables.append({
                                    "page": page_num + 1,
                                    "table_index": table_idx,
                                    "data": table,
                                    "source": "pdfplumber"
                                })

        except Exception as e:
            print(f"Table extraction failed: {e}")

        return tables

    @staticmethod
    def extract_text_from_pdf(file_content: bytes, ocr_mode: str = "simple") -> str:
        """
        Extract text from PDF using the specified OCR mode.

        Args:
            file_content: The PDF file content as bytes
            ocr_mode: "simple" for fast pdfplumber/pypdf extraction,
                      "advanced" for exclusive PaddleOCR processing

        Simple mode:
            1. Try pdfplumber first (for native text PDFs)
            2. Falls back to pypdf if pdfplumber fails
            3. Uses PaddleOCR only if text extraction is insufficient

        Advanced mode:
            Uses PaddleOCR exclusively for all pages (best for scanned docs, invoices, tables)
        """
        # Advanced mode: Use PaddleOCR exclusively
        if ocr_mode == "advanced":
            print("Using Advanced OCR (PaddleOCR) for all pages...")
            return PDFProcessor.extract_text_with_paddleocr(file_content)

        # Simple mode: Try native extraction first
        text = ""

        try:
            # Try pdfplumber first (better for tables and complex layouts)
            with pdfplumber.open(io.BytesIO(file_content)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"

                    # Also extract tables and format them
                    tables = page.extract_tables()
                    if tables:
                        for table in tables:
                            if table:
                                text += "\n[TABLE]\n"
                                for row in table:
                                    row_text = " | ".join([str(cell) if cell else "" for cell in row])
                                    text += row_text + "\n"
                                text += "[/TABLE]\n\n"

        except Exception as e:
            print(f"pdfplumber failed: {e}, trying pypdf...")

        # If pdfplumber didn't extract much, try pypdf
        if len(text.strip()) < 50:
            try:
                reader = PdfReader(io.BytesIO(file_content))
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            except Exception as e:
                print(f"pypdf also failed: {e}")

        # If still not enough text, fall back to PaddleOCR
        if len(text.strip()) < 50:
            print("Text extraction insufficient, falling back to PaddleOCR...")
            ocr_text = PDFProcessor.extract_text_with_paddleocr(file_content)
            if ocr_text:
                text = ocr_text

        return text.strip()

    @staticmethod
    def extract_requirements(text: str) -> List[str]:
        """
        Parse requirement text to extract key compliance requirements.
        Returns a list of requirement strings.
        """
        requirements = []

        # Split by common delimiters (numbered lists, bullet points, newlines)
        lines = re.split(r'[\n\r]+', text)

        for line in lines:
            line = line.strip()
            # Skip empty lines and very short lines
            if len(line) < 10:
                continue

            # Remove numbering prefixes like "1.", "1)", "a.", etc.
            line = re.sub(r'^[\d\.\)\-\*•]+\s*', '', line)

            # Check if line contains relevant keywords
            line_lower = line.lower()
            if any(keyword in line_lower for keyword in PDFProcessor.REQUIREMENT_KEYWORDS):
                requirements.append(line)

        # If no specific requirements found, treat each significant line as a requirement
        if not requirements:
            for line in lines:
                line = line.strip()
                if len(line) > 20:  # Reasonable length for a requirement
                    requirements.append(line)

        return requirements[:20]  # Limit to 20 requirements

    @staticmethod
    def check_compliance(requirement_text: str, document_text: str) -> Dict:
        """
        Check if a document meets the requirements.
        Returns a dict with compliance details.
        """
        requirements = PDFProcessor.extract_requirements(requirement_text)
        doc_lower = document_text.lower()

        matches = []
        missing = []

        for req in requirements:
            req_lower = req.lower()
            # Extract key terms from requirement
            key_terms = [w for w in req_lower.split() if len(w) > 3 and w in PDFProcessor.REQUIREMENT_KEYWORDS]

            if not key_terms:
                # Use significant words from the requirement
                key_terms = [w for w in req_lower.split() if len(w) > 4][:3]

            # Check if key terms appear in document
            found_terms = [term for term in key_terms if term in doc_lower]

            if len(found_terms) >= len(key_terms) * 0.5:  # At least 50% of terms found
                matches.append({
                    "requirement": req,
                    "found_terms": found_terms,
                    "status": "matched"
                })
            else:
                missing.append({
                    "requirement": req,
                    "missing_terms": [t for t in key_terms if t not in doc_lower],
                    "status": "missing"
                })

        total = len(requirements)
        matched = len(matches)

        return {
            "total_requirements": total,
            "matched_count": matched,
            "missing_count": len(missing),
            "compliance_score": matched / total if total > 0 else 1.0,
            "matches": matches,
            "missing": missing
        }

    @staticmethod
    def analyze_document(document_text: str) -> Dict:
        """
        Analyze a document to extract key information.
        """
        doc_lower = document_text.lower()

        # Find which keywords are present
        found_keywords = [kw for kw in PDFProcessor.REQUIREMENT_KEYWORDS if kw in doc_lower]

        # Try to extract common fields
        extracted_data = {}

        # Look for dates (various formats)
        date_patterns = [
            r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}',
            r'\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{2,4}',
        ]
        for pattern in date_patterns:
            dates = re.findall(pattern, doc_lower)
            if dates:
                extracted_data["dates"] = dates[:5]
                break

        # Look for currency amounts
        amount_pattern = r'(?:usd|eur|gbp|inr|aed)?\s*[\d,]+\.?\d*'
        amounts = re.findall(amount_pattern, doc_lower)
        if amounts:
            extracted_data["amounts"] = [a.strip() for a in amounts if len(a.strip()) > 2][:5]

        return {
            "found_keywords": found_keywords,
            "extracted_data": extracted_data,
            "text_length": len(document_text),
            "has_content": len(document_text) > 100
        }
