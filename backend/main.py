from fastapi import FastAPI, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import uuid
import asyncio
import os
from pathlib import Path
from datetime import datetime
from models import (
    PipelineStatus, AnalysisResult, ComplianceReport, JobResponse,
    DetailedComplianceResult, RequiredDocumentInfo, QualitativeCheckResult,
    MatchedDocumentInfo
)
from pdf_processor import PDFProcessor
from swift_parser import SwiftMT700Parser, ComplianceEngine

# Create logs directory
LOGS_DIR = Path(__file__).parent / "logs"
LOGS_DIR.mkdir(exist_ok=True)

app = FastAPI(title="SWIFT Document Automation")

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify the frontend origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for jobs (mock database)
jobs = {}

# Store uploaded file contents
file_storage = {}

def save_ocr_log(job_id: str, swift_file: str, swift_text: str, document_texts: dict, results: list, created_at: datetime):
    """
    Save OCR results and analysis to a markdown file.
    """
    # Create job-specific directory
    timestamp = created_at.strftime("%Y%m%d_%H%M%S")
    job_dir = LOGS_DIR / f"{timestamp}_{job_id[:8]}"
    job_dir.mkdir(exist_ok=True)

    # Save main report
    report_path = job_dir / "report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"# OCR Analysis Report\n\n")
        f.write(f"**Job ID:** `{job_id}`\n\n")
        f.write(f"**Date:** {created_at.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"---\n\n")

        # SWIFT Requirements section
        f.write(f"## SWIFT Requirements Document\n\n")
        f.write(f"**Filename:** `{swift_file}`\n\n")
        f.write(f"### Extracted Text:\n\n")
        f.write(f"```\n{swift_text if swift_text else '(No text extracted)'}\n```\n\n")
        f.write(f"---\n\n")

        # Client Documents section
        f.write(f"## Client Documents\n\n")
        for doc_name, doc_text in document_texts.items():
            f.write(f"### {doc_name}\n\n")
            f.write(f"**Text Length:** {len(doc_text)} characters\n\n")
            f.write(f"#### Extracted Text:\n\n")
            f.write(f"```\n{doc_text if doc_text else '(No text extracted)'}\n```\n\n")

        f.write(f"---\n\n")

        # Results section
        f.write(f"## Compliance Results\n\n")
        for result in results:
            status_emoji = "✅" if result.compliant else "❌"
            f.write(f"### {status_emoji} {result.document_name}\n\n")
            f.write(f"- **Compliant:** {result.compliant}\n")
            f.write(f"- **Confidence Score:** {result.confidence_score * 100:.0f}%\n")
            f.write(f"- **Details:** {result.details}\n\n")

    # Save individual document OCR results
    swift_ocr_path = job_dir / f"swift_requirement.md"
    with open(swift_ocr_path, "w", encoding="utf-8") as f:
        f.write(f"# SWIFT Requirement OCR Result\n\n")
        f.write(f"**Filename:** `{swift_file}`\n\n")
        f.write(f"**Extracted at:** {created_at.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"---\n\n")
        f.write(swift_text if swift_text else "(No text extracted)")

    for doc_name, doc_text in document_texts.items():
        # Sanitize filename
        safe_name = doc_name.replace("/", "_").replace("\\", "_").replace(" ", "_")
        doc_ocr_path = job_dir / f"doc_{safe_name}.md"
        with open(doc_ocr_path, "w", encoding="utf-8") as f:
            f.write(f"# Document OCR Result\n\n")
            f.write(f"**Filename:** `{doc_name}`\n\n")
            f.write(f"**Extracted at:** {created_at.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(f"---\n\n")
            f.write(doc_text if doc_text else "(No text extracted)")

    return str(job_dir)


async def run_pipeline(job_id: str):
    """
    Runs the actual pipeline processing: OCR -> Classification -> Compliance Check
    """
    jobs[job_id]["status"] = PipelineStatus.PROCESSING
    jobs[job_id]["current_step"] = "ocr"

    # Get OCR mode from job settings (default to "simple")
    ocr_mode = jobs[job_id].get("ocr_mode", "simple")
    print(f"Running pipeline with OCR mode: {ocr_mode}")

    try:
        # Step 1: OCR/Text Extraction from SWIFT requirement
        await asyncio.sleep(1)  # Small delay for UI feedback
        swift_content = file_storage.get(f"{job_id}_swift", b"")
        swift_text = PDFProcessor.extract_text_from_pdf(swift_content, ocr_mode=ocr_mode)
        jobs[job_id]["swift_text"] = swift_text
        jobs[job_id]["current_step"] = "classification"

        # Parse SWIFT MT700 document
        print("Parsing SWIFT MT700 document...")
        swift_context, required_docs = SwiftMT700Parser.parse(swift_text)
        print(f"Found {len(required_docs)} required documents in :46A: field")

        # Step 2: Extract and classify documents
        await asyncio.sleep(1)
        document_texts = {}
        for doc_name in jobs[job_id]["documents"]:
            doc_content = file_storage.get(f"{job_id}_{doc_name}", b"")
            doc_text = PDFProcessor.extract_text_from_pdf(doc_content, ocr_mode=ocr_mode)
            document_texts[doc_name] = doc_text
        jobs[job_id]["current_step"] = "compliance"

        # Store document texts for logging
        jobs[job_id]["document_texts"] = document_texts

        # Step 3: Run compliance checks using the new compliance engine
        await asyncio.sleep(1)

        # Check each document against requirements
        print("Running compliance check...")
        document_results = []
        for doc_name, doc_text in document_texts.items():
            result = ComplianceEngine.check_document_compliance(
                document_name=doc_name,
                document_text=doc_text,
                context=swift_context,
                required_docs=required_docs
            )
            document_results.append(result)

        # Generate comprehensive report
        compliance_report = ComplianceEngine.generate_compliance_report(
            context=swift_context,
            required_docs=required_docs,
            document_results=document_results
        )

        # Build legacy results for backward compatibility
        results = []
        for res in document_results:
            results.append(AnalysisResult(
                document_name=res.document_name,
                compliant=res.compliant,
                details=res.details,
                confidence_score=round(res.confidence_score, 2)
            ))

        # Build detailed compliance result
        detailed_compliance = DetailedComplianceResult(
            swift_reference=swift_context.credit_number,
            applicant=swift_context.applicant,
            beneficiary=swift_context.beneficiary,
            amount=swift_context.credit_amount,
            currency=swift_context.currency,
            required_documents=[
                RequiredDocumentInfo(
                    index=rd.index,
                    document_type=rd.document_type.value,
                    description=rd.description,
                    display_name=rd.display_name,
                    quantity=rd.quantity_original + rd.quantity_copies,
                    original_required=rd.quantity_original > 0,
                    copy_required=rd.quantity_copies > 0
                ) for rd in required_docs
            ],
            quantitative_passed=compliance_report["quantitative_analysis"]["score"] >= 80,
            matched_documents=[
                MatchedDocumentInfo(
                    requirement_name=m["requirement_name"],
                    requirement_index=m["requirement_index"],
                    uploaded_file=m["uploaded_file"],
                    document_type=m["document_type"]
                ) for m in compliance_report["quantitative_analysis"]["matched_requirements"]
            ],
            missing_documents=compliance_report["quantitative_analysis"]["missing_documents"],
            unmatched_uploads=compliance_report["quantitative_analysis"]["unmatched_uploads"],
            qualitative_results=[
                QualitativeCheckResult(
                    document_name=res.document_name,
                    document_type=res.detected_type.value,
                    field_matches={c["check"]: c["passed"] for c in res.context_checks},
                    discrepancies=[c["issue"] for c in res.context_checks if c["issue"]],
                    match_score=res.confidence_score,
                    classification_reasoning=getattr(res, 'classification_reasoning', '')
                ) for res in document_results
            ],
            overall_compliant=compliance_report["overall_status"] == "COMPLIANT",
            compliance_summary=f"Overall Score: {compliance_report['overall_score']}%. Status: {compliance_report['overall_status']}. "
                              f"Quantitative: {compliance_report['quantitative_analysis']['score']}%, "
                              f"Qualitative: {compliance_report['qualitative_analysis']['score']}%."
        )

        jobs[job_id]["status"] = PipelineStatus.COMPLETED
        jobs[job_id]["results"] = results
        jobs[job_id]["detailed_compliance"] = detailed_compliance
        jobs[job_id]["completed_at"] = datetime.now()
        jobs[job_id]["current_step"] = "done"

        # Save OCR results to log files
        log_dir = save_ocr_log(
            job_id=job_id,
            swift_file=jobs[job_id]["swift_file"],
            swift_text=swift_text,
            document_texts=document_texts,
            results=results,
            created_at=jobs[job_id]["created_at"]
        )
        jobs[job_id]["log_dir"] = log_dir
        print(f"OCR results saved to: {log_dir}")
        print(f"Compliance check completed. Overall: {compliance_report['overall_status']}")

    except Exception as e:
        import traceback
        print(f"Pipeline error: {e}")
        traceback.print_exc()
        jobs[job_id]["status"] = PipelineStatus.FAILED
        jobs[job_id]["error"] = str(e)

@app.post("/upload/swift", response_model=JobResponse)
async def upload_swift(file: UploadFile = File(...)):
    # Parse the SWIFT requirement file
    job_id = str(uuid.uuid4())

    # Read and store file content
    file_content = await file.read()
    file_storage[f"{job_id}_swift"] = file_content

    jobs[job_id] = {
        "id": job_id,
        "status": PipelineStatus.PENDING,
        "swift_file": file.filename,
        "documents": [],
        "created_at": datetime.now(),
        "results": [],
        "current_step": "pending"
    }
    return JobResponse(job_id=job_id, message="SWIFT requirement uploaded successfully.")

@app.post("/upload/documents/{job_id}", response_model=JobResponse)
async def upload_documents(job_id: str, files: List[UploadFile] = File(...)):
    if job_id not in jobs:
        return JobResponse(job_id=job_id, message="Job not found.")

    for file in files:
        # Read and store file content
        file_content = await file.read()
        file_storage[f"{job_id}_{file.filename}"] = file_content
        jobs[job_id]["documents"].append(file.filename)

    return JobResponse(job_id=job_id, message=f"{len(files)} documents uploaded.")

@app.post("/analyze/{job_id}", response_model=JobResponse)
async def analyze_documents(job_id: str, background_tasks: BackgroundTasks, ocr_mode: str = "simple"):
    """
    Start document analysis.

    Args:
        job_id: The job ID from upload
        ocr_mode: "simple" for fast extraction, "advanced" for PaddleOCR on all pages
    """
    if job_id not in jobs:
        return JobResponse(job_id=job_id, message="Job not found.")

    # Store OCR mode in job settings
    jobs[job_id]["ocr_mode"] = ocr_mode

    background_tasks.add_task(run_pipeline, job_id)
    return JobResponse(job_id=job_id, message=f"Analysis started with {ocr_mode} OCR mode.")

@app.get("/status/{job_id}", response_model=PipelineStatus)
async def get_status(job_id: str):
    if job_id not in jobs:
        return PipelineStatus.FAILED
    return jobs[job_id]["status"]

@app.get("/report/{job_id}", response_model=ComplianceReport)
async def get_report(job_id: str):
    if job_id not in jobs:
        # Return empty/failed report
        return ComplianceReport(
            job_id=job_id,
            status=PipelineStatus.FAILED,
            results=[],
            detailed_compliance=None,
            created_at=datetime.now()
        )

    job = jobs[job_id]
    return ComplianceReport(
        job_id=job_id,
        status=job["status"],
        results=job["results"],
        detailed_compliance=job.get("detailed_compliance"),
        created_at=job["created_at"]
    )

@app.get("/")
async def root():
    return {"message": "SWIFT Document Automation API is running"}
