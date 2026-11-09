from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime

class PipelineStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class DocumentType(str, Enum):
    SWIFT = "swift"
    PDF = "pdf"

class AnalysisResult(BaseModel):
    document_name: str
    compliant: bool
    details: str
    confidence_score: float

# Enhanced compliance models
class RequiredDocumentInfo(BaseModel):
    """Information about a required document from SWIFT :46A: field"""
    index: int = 0  # Unique index
    document_type: str
    description: str
    display_name: str = ""  # Human-readable name
    quantity: Optional[int] = None
    original_required: bool = False
    copy_required: bool = False

class QualitativeCheckResult(BaseModel):
    """Result of qualitative check for a single document"""
    document_name: str
    document_type: str
    field_matches: Dict[str, Any]  # Which SWIFT fields matched
    discrepancies: List[str]  # List of discrepancies found
    match_score: float
    classification_reasoning: str = ""  # Why the AI classified it this way

class MatchedDocumentInfo(BaseModel):
    """Info about a matched document requirement"""
    requirement_name: str  # Display name of the requirement
    requirement_index: int  # Index in requirements list
    uploaded_file: str  # Name of the uploaded file that matched
    document_type: str  # Type of document

class DetailedComplianceResult(BaseModel):
    """Detailed compliance result with quantitative and qualitative checks"""
    # SWIFT parsing results
    swift_reference: Optional[str] = None
    applicant: Optional[str] = None
    beneficiary: Optional[str] = None
    amount: Optional[str] = None
    currency: Optional[str] = None

    # Required documents from :46A:
    required_documents: List[RequiredDocumentInfo] = []

    # Quantitative check
    quantitative_passed: bool = False
    matched_documents: List[MatchedDocumentInfo] = []  # Now includes both requirement and file info
    missing_documents: List[str] = []  # Display names of missing requirements
    unmatched_uploads: List[str] = []  # Files that didn't match any requirement

    # Qualitative check
    qualitative_results: List[QualitativeCheckResult] = []

    # Overall
    overall_compliant: bool = False
    compliance_summary: str = ""

class ComplianceReport(BaseModel):
    job_id: str
    status: PipelineStatus
    results: List[AnalysisResult]
    detailed_compliance: Optional[DetailedComplianceResult] = None
    created_at: datetime

class JobResponse(BaseModel):
    job_id: str
    message: str
