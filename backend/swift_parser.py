"""
SWIFT MT700 Documentary Credit Parser and Compliance Engine.

This module parses SWIFT MT700 messages (Letters of Credit) and performs
compliance checking against uploaded documents.

SWIFT MT700 Field Reference:
- :20: Documentary Credit Number
- :31C: Date of Issue
- :31D: Date and Place of Expiry
- :32B: Currency Code, Amount
- :39A: Percentage Credit Amount Tolerance
- :40A: Form of Documentary Credit
- :40E: Applicable Rules
- :41A: Available With ... By ...
- :42C: Drafts at ...
- :43P: Partial Shipments
- :43T: Transhipment
- :44A: Place of Taking in Charge/Dispatch from .../Place of Receipt
- :44E: Port of Loading/Airport of Departure
- :44F: Port of Discharge/Airport of Destination
- :44B: Place of Final Destination/For Transportation to .../Place of Delivery
- :44C: Latest Date of Shipment
- :45A: Description of Goods and/or Services
- :46A: Documents Required  <-- KEY FIELD FOR COMPLIANCE
- :47A: Additional Conditions
- :48: Period for Presentation
- :49: Confirmation Instructions
- :50: Applicant
- :59: Beneficiary
- :71D: Charges
- :78: Instructions to the Paying/Accepting/Negotiating Bank

Workflow:
1. Parse SWIFT MT700 to extract all fields
2. Extract context information (applicant, beneficiary, amount, ports, goods, etc.)
3. Parse :46A to get list of required documents with their specifications
4. For each uploaded document:
   a. Classify what type of document it is (invoice, B/L, certificate, etc.)
   b. Quantitative check: Is this document in the required list?
   c. Qualitative check: Does the document content match the SWIFT context?
5. Generate compliance report with findings
"""

import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum


class DocumentType(Enum):
    """Types of documents commonly required in Letters of Credit."""
    COMMERCIAL_INVOICE = "commercial_invoice"
    BILL_OF_LADING = "bill_of_lading"
    CERTIFICATE_OF_ORIGIN = "certificate_of_origin"
    PACKING_LIST = "packing_list"
    CERTIFICATE_OF_ANALYSIS = "certificate_of_analysis"
    PHYTOSANITARY_CERTIFICATE = "phytosanitary_certificate"
    CERTIFICATE_OF_CONFORMITY = "certificate_of_conformity"
    SANITARY_CERTIFICATE = "sanitary_certificate"
    INSURANCE_CERTIFICATE = "insurance_certificate"
    INSPECTION_CERTIFICATE = "inspection_certificate"
    WEIGHT_CERTIFICATE = "weight_certificate"
    BENEFICIARY_ATTESTATION = "beneficiary_attestation"
    DRAFT = "draft"
    OTHER = "other"


@dataclass
class RequiredDocument:
    """Represents a document required by the L/C."""
    document_type: DocumentType
    description: str
    index: int = 0  # Unique index within the requirements list
    quantity_original: int = 1
    quantity_copies: int = 0
    must_be_signed: bool = False
    must_be_stamped: bool = False
    issued_by: Optional[str] = None
    special_requirements: List[str] = field(default_factory=list)
    raw_text: str = ""
    matched_by: Optional[str] = None  # Filename of the document that matched this requirement

    @property
    def display_name(self) -> str:
        """Human-readable name for this requirement."""
        type_name = self.document_type.value.replace('_', ' ').title()
        # Use first 50 chars of description for uniqueness
        short_desc = self.description[:50].strip()
        if short_desc:
            return f"{type_name} ({short_desc}...)"
        return f"{type_name} #{self.index + 1}"


@dataclass
class SwiftContext:
    """Context information extracted from SWIFT MT700."""
    # Parties
    applicant: str = ""
    applicant_address: str = ""
    applicant_nif: str = ""  # Tax ID
    beneficiary: str = ""
    beneficiary_address: str = ""

    # Credit details
    credit_number: str = ""
    credit_amount: str = ""
    currency: str = ""
    tolerance: str = ""

    # Dates
    issue_date: str = ""
    expiry_date: str = ""
    latest_shipment_date: str = ""

    # Shipping
    port_of_loading: str = ""
    port_of_discharge: str = ""
    place_of_receipt: str = ""
    place_of_delivery: str = ""

    # Goods
    goods_description: str = ""
    origin_country: str = ""
    proforma_invoice: str = ""
    incoterms: str = ""

    # Additional
    partial_shipments: str = ""
    transhipment: str = ""
    language_requirement: str = ""

    # Raw fields
    raw_fields: Dict[str, str] = field(default_factory=dict)


@dataclass
class ComplianceResult:
    """Result of compliance check for a single document."""
    document_name: str
    detected_type: DocumentType
    is_required: bool
    matched_requirement: Optional[RequiredDocument]

    # Quantitative check
    quantity_check_passed: bool = True
    quantity_issues: List[str] = field(default_factory=list)

    # Matched requirement info
    matched_requirement_index: int = -1  # Index of matched requirement
    matched_requirement_name: str = ""  # Display name of matched requirement

    # Qualitative check
    context_checks: List[Dict] = field(default_factory=list)
    context_check_passed: bool = True

    # Overall
    compliant: bool = False
    confidence_score: float = 0.0
    details: str = ""
    issues: List[str] = field(default_factory=list)

    # Classification info
    classification_reasoning: str = ""  # Why this classification was chosen


class SwiftMT700Parser:
    """Parser for SWIFT MT700 Documentary Credit messages."""

    # Field patterns
    FIELD_PATTERN = re.compile(r':(\d{2}[A-Z]?):(.+?)(?=:\d{2}[A-Z]?:|$)', re.DOTALL)

    # Document type keywords for classification
    DOCUMENT_KEYWORDS = {
        DocumentType.COMMERCIAL_INVOICE: [
            "facture commerciale", "commercial invoice", "invoice", "factura"
        ],
        DocumentType.BILL_OF_LADING: [
            "connaissement", "bill of lading", "b/l", "bl", "connaissements maritime"
        ],
        DocumentType.CERTIFICATE_OF_ORIGIN: [
            "certificat d'origine", "certificate of origin", "origin certificate"
        ],
        DocumentType.PACKING_LIST: [
            "liste de colisage", "packing list", "liste colisage"
        ],
        DocumentType.CERTIFICATE_OF_ANALYSIS: [
            "certificat d'analyse", "certificate of analysis", "analyse physico-chimique",
            "bacteriologique", "analysis certificate"
        ],
        DocumentType.PHYTOSANITARY_CERTIFICATE: [
            "phytosanitaire", "phytosanitary", "certificat phytosanitaire"
        ],
        DocumentType.CERTIFICATE_OF_CONFORMITY: [
            "certificat de conformite", "certificate of conformity", "conformity"
        ],
        DocumentType.SANITARY_CERTIFICATE: [
            "certificat sanitaire", "sanitary certificate", "health certificate"
        ],
        DocumentType.INSURANCE_CERTIFICATE: [
            "assurance", "insurance", "certificat d'assurance"
        ],
        DocumentType.BENEFICIARY_ATTESTATION: [
            "attestation", "beneficiaire certifiant", "beneficiary certifying"
        ],
    }

    @classmethod
    def parse(cls, swift_text: str) -> Tuple[SwiftContext, List[RequiredDocument]]:
        """
        Parse SWIFT MT700 text and extract context and required documents.

        Returns:
            Tuple of (SwiftContext, List[RequiredDocument])
        """
        # Clean up text
        swift_text = swift_text.replace('\r\n', '\n').replace('\r', '\n')

        # Extract all fields
        raw_fields = cls._extract_fields(swift_text)

        # Build context
        context = cls._build_context(raw_fields)

        # Parse required documents from :46A
        required_docs = cls._parse_required_documents(raw_fields.get('46A', ''))

        return context, required_docs

    @classmethod
    def _extract_fields(cls, text: str) -> Dict[str, str]:
        """Extract all SWIFT fields from text."""
        fields = {}

        # Try regex pattern first
        matches = cls.FIELD_PATTERN.findall(text)
        for field_code, content in matches:
            fields[field_code] = content.strip()

        # Also try line-by-line for better capture
        current_field = None
        current_content = []

        for line in text.split('\n'):
            line = line.strip()
            # Check if line starts a new field
            field_match = re.match(r'^:(\d{2}[A-Z]?):', line)
            if field_match:
                # Save previous field
                if current_field and current_content:
                    fields[current_field] = '\n'.join(current_content)
                # Start new field
                current_field = field_match.group(1)
                content_start = line[len(field_match.group(0)):]
                current_content = [content_start] if content_start else []
            elif current_field:
                current_content.append(line)

        # Save last field
        if current_field and current_content:
            fields[current_field] = '\n'.join(current_content)

        return fields

    @classmethod
    def _build_context(cls, fields: Dict[str, str]) -> SwiftContext:
        """Build SwiftContext from extracted fields."""
        context = SwiftContext()
        context.raw_fields = fields

        # Credit number
        context.credit_number = fields.get('20', '').strip()

        # Dates
        context.issue_date = fields.get('31C', '').strip()
        context.expiry_date = fields.get('31D', '').strip()

        # Amount
        amount_field = fields.get('32B', '')
        if amount_field:
            # Format: CURRENCYAMOUNT e.g., USD831666,96
            match = re.match(r'([A-Z]{3})(\d[\d,\.]+)', amount_field.replace(' ', ''))
            if match:
                context.currency = match.group(1)
                context.credit_amount = match.group(2)

        # Tolerance
        context.tolerance = fields.get('39A', '').strip()

        # Applicant (field 50)
        applicant_text = fields.get('50', '')
        context.applicant = applicant_text.split('\n')[0] if applicant_text else ''
        context.applicant_address = '\n'.join(applicant_text.split('\n')[1:]) if applicant_text else ''
        # Extract NIF
        nif_match = re.search(r'NIF\s*(\d+)', applicant_text)
        if nif_match:
            context.applicant_nif = nif_match.group(1)

        # Beneficiary (field 59)
        beneficiary_text = fields.get('59', '')
        context.beneficiary = beneficiary_text.split('\n')[0] if beneficiary_text else ''
        context.beneficiary_address = '\n'.join(beneficiary_text.split('\n')[1:]) if beneficiary_text else ''

        # Ports
        context.port_of_loading = fields.get('44E', '').strip()
        context.port_of_discharge = fields.get('44F', '').strip()

        # Goods description (field 45A)
        goods_text = fields.get('45A', '')
        context.goods_description = goods_text

        # Extract origin country
        origin_match = re.search(r'ORIGINE[^:]*:\s*(\w+)', goods_text, re.IGNORECASE)
        if origin_match:
            context.origin_country = origin_match.group(1)

        # Extract proforma invoice reference
        proforma_match = re.search(r'FACTURE PROFORMA[^N]*No?\s*([\w\d]+)', goods_text, re.IGNORECASE)
        if proforma_match:
            context.proforma_invoice = proforma_match.group(1)

        # Extract incoterms
        inco_match = re.search(r'((?:CPT|CIF|FOB|CFR|EXW|FCA|DAP|DDP)[^,\n]+)', goods_text, re.IGNORECASE)
        if inco_match:
            context.incoterms = inco_match.group(1).strip()

        # Partial shipments and transhipment
        context.partial_shipments = fields.get('43P', '').strip()
        context.transhipment = fields.get('43T', '').strip()

        # Additional conditions (field 47A) - look for language requirement
        additional = fields.get('47A', '')
        if 'FRANCAIS' in additional.upper() or 'ANGLAIS' in additional.upper():
            lang_match = re.search(r'ETABLIS EN\s+([^\n]+)', additional, re.IGNORECASE)
            if lang_match:
                context.language_requirement = lang_match.group(1).strip()

        return context

    @classmethod
    def _parse_required_documents(cls, field_46a: str) -> List[RequiredDocument]:
        """Parse field 46A to extract list of required documents."""
        required_docs = []

        if not field_46a:
            return required_docs

        # Split by '+' which typically separates document requirements
        doc_entries = re.split(r'\n?\+', field_46a)

        index = 0
        for entry in doc_entries:
            entry = entry.strip()
            if not entry or len(entry) < 10:
                continue

            doc = cls._parse_single_document_requirement(entry, index)
            if doc:
                required_docs.append(doc)
                index += 1

        return required_docs

    @classmethod
    def _parse_single_document_requirement(cls, text: str, index: int = 0) -> Optional[RequiredDocument]:
        """Parse a single document requirement entry."""
        text_lower = text.lower()

        # Detect document type
        doc_type = DocumentType.OTHER
        for dtype, keywords in cls.DOCUMENT_KEYWORDS.items():
            if any(kw in text_lower for kw in keywords):
                doc_type = dtype
                break

        # Extract quantity (originals)
        qty_original = 1
        qty_copies = 0

        # Patterns like "04 FACTURES", "2/3 CONNAISSEMENTS", "ORIGINAL + 02 COPIES"
        qty_match = re.search(r'(\d+)\s*/\s*(\d+)', text)
        if qty_match:
            qty_original = int(qty_match.group(1))
            qty_copies = int(qty_match.group(2)) - int(qty_match.group(1))
        else:
            orig_match = re.search(r'(\d+)\s*(?:ORIGINAL|FACTURE|CONNAISSEMENT|CERTIFICAT)', text, re.IGNORECASE)
            if orig_match:
                qty_original = int(orig_match.group(1))

            copy_match = re.search(r'(\d+)\s*COPI', text, re.IGNORECASE)
            if copy_match:
                qty_copies = int(copy_match.group(1))

        # Check for signature/stamp requirements
        must_be_signed = bool(re.search(r'SIGN[EÉ]', text, re.IGNORECASE))
        must_be_stamped = bool(re.search(r'CACHET', text, re.IGNORECASE))

        # Extract issuer
        issued_by = None
        issuer_match = re.search(r'(?:EMIS|SIGNE|VISEE?)\s+PAR\s+([^,\n]+)', text, re.IGNORECASE)
        if issuer_match:
            issued_by = issuer_match.group(1).strip()

        # Extract special requirements
        special_reqs = []
        if 'DETAILLEE' in text.upper() or 'DETAILED' in text.upper():
            special_reqs.append("Must be detailed")
        if 'MENTIONNANT' in text.upper():
            mentions = re.findall(r'MENTIONNANT\s+([^,\n]+)', text, re.IGNORECASE)
            for m in mentions:
                special_reqs.append(f"Must mention: {m.strip()}")
        if 'ON BOARD' in text.upper():
            special_reqs.append("Must be 'On Board'")
        if "A L'ORDRE" in text.upper() or "TO THE ORDER" in text.upper():
            order_match = re.search(r"(?:A L'ORDRE|TO THE ORDER)\s+(?:DU|OF)\s+([^,\n]+)", text, re.IGNORECASE)
            if order_match:
                special_reqs.append(f"To the order of: {order_match.group(1).strip()}")
        if 'FRET PAYE' in text.upper() or 'FREIGHT PAID' in text.upper():
            special_reqs.append("Freight paid")

        return RequiredDocument(
            document_type=doc_type,
            description=text[:200],
            index=index,
            quantity_original=qty_original,
            quantity_copies=qty_copies,
            must_be_signed=must_be_signed,
            must_be_stamped=must_be_stamped,
            issued_by=issued_by,
            special_requirements=special_reqs,
            raw_text=text
        )


class ComplianceEngine:
    """Engine for checking document compliance against SWIFT L/C requirements."""

    # Flag to enable/disable agent-based classification
    use_agent_classification = True

    @classmethod
    def classify_document(cls, document_text: str, document_name: str = "Unknown") -> Tuple[DocumentType, float, str]:
        """
        Classify a document based on its content using AI agent or keyword fallback.

        Returns:
            Tuple of (DocumentType, confidence_score, reasoning)
        """
        # Try agent-based classification first
        if cls.use_agent_classification:
            try:
                from document_classifier_agent import classify_document_with_agent, DocumentType as AgentDocType

                agent_doc_type, confidence, reasoning = classify_document_with_agent(document_text, document_name)

                # Convert agent DocumentType to local DocumentType
                doc_type = DocumentType(agent_doc_type.value)
                print(f"Agent classified '{document_name}' as {doc_type.value} (confidence: {confidence:.2f})")
                return doc_type, confidence, reasoning

            except ImportError as e:
                print(f"Agent classification not available: {e}")
            except Exception as e:
                print(f"Agent classification failed, falling back to keyword-based: {e}")

        # Fallback to keyword-based classification
        return cls._keyword_classify(document_text)

    @classmethod
    def _keyword_classify(cls, document_text: str) -> Tuple[DocumentType, float, str]:
        """
        Fallback keyword-based classification.

        Returns:
            Tuple of (DocumentType, confidence_score, reasoning)
        """
        text_lower = document_text.lower()

        scores = {}
        for doc_type, keywords in SwiftMT700Parser.DOCUMENT_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            if score > 0:
                scores[doc_type] = score

        if not scores:
            return DocumentType.OTHER, 0.0, "NO MATCH FOUND: No matching keywords found. This document does not appear to be a standard trade finance document."

        best_type = max(scores, key=scores.get)
        confidence = min(scores[best_type] / 3, 1.0)  # Normalize to max 1.0

        return best_type, confidence, f"Keyword match: found {scores[best_type]} matching keywords"

    @classmethod
    def check_document_compliance(
        cls,
        document_name: str,
        document_text: str,
        context: SwiftContext,
        required_docs: List[RequiredDocument]
    ) -> ComplianceResult:
        """
        Check a single document for compliance against SWIFT requirements.

        Args:
            document_name: Name of the document file
            document_text: Extracted text from the document
            context: SwiftContext with L/C information
            required_docs: List of required documents from :46A

        Returns:
            ComplianceResult with detailed findings
        """
        # Classify document using agent or keyword fallback
        doc_type, type_confidence, classification_reasoning = cls.classify_document(document_text, document_name)

        # If classified as OTHER, this is explicitly "no match"
        if doc_type == DocumentType.OTHER:
            result = ComplianceResult(
                document_name=document_name,
                detected_type=doc_type,
                is_required=False,
                matched_requirement=None,
                matched_requirement_index=-1,
                matched_requirement_name="",
                quantity_check_passed=False,
                context_checks=[],
                context_check_passed=False,
                compliant=False,
                confidence_score=0.0,
                details=f"❌ NO MATCH: This document could not be identified as any standard trade finance document type. {classification_reasoning}",
                issues=["Document type 'other' - does not match any required document from the SWIFT L/C"],
                classification_reasoning=classification_reasoning
            )
            return result

        # Find matching requirement that hasn't been matched yet
        matched_req = None
        for req in required_docs:
            if req.document_type == doc_type and req.matched_by is None:
                matched_req = req
                break

        # Initialize result
        result = ComplianceResult(
            document_name=document_name,
            detected_type=doc_type,
            is_required=matched_req is not None,
            matched_requirement=matched_req,
            matched_requirement_index=matched_req.index if matched_req else -1,
            matched_requirement_name=matched_req.display_name if matched_req else "",
            quantity_check_passed=True,  # We can't check quantity from single doc
            context_checks=[],
            context_check_passed=True,
            compliant=False,
            confidence_score=type_confidence,
            details="",
            issues=[],
            classification_reasoning=classification_reasoning
        )

        if not matched_req:
            result.issues.append(f"Document type '{doc_type.value}' not found in required documents list")
            result.details = f"⚠️ NO MATCH: This document ({doc_type.value.replace('_', ' ').title()}) does not match any required document from the SWIFT L/C. {classification_reasoning}"
            result.compliant = False
            result.confidence_score = 0.0
            return result

        # Mark this requirement as matched by this document
        matched_req.matched_by = document_name

        # Perform context checks based on document type
        context_checks = cls._perform_context_checks(document_text, context, doc_type)
        result.context_checks = context_checks

        # Evaluate context checks
        failed_checks = [c for c in context_checks if not c['passed']]
        result.context_check_passed = len(failed_checks) == 0

        for fc in failed_checks:
            result.issues.append(fc['issue'])

        # Check special requirements
        if matched_req.must_be_signed:
            if not cls._check_for_signature(document_text):
                result.issues.append("Document should be signed but no signature indication found")

        if matched_req.must_be_stamped:
            if not cls._check_for_stamp(document_text):
                result.issues.append("Document should be stamped/sealed but no stamp indication found")

        # Calculate overall compliance
        total_checks = len(context_checks) + (1 if matched_req.must_be_signed else 0) + (1 if matched_req.must_be_stamped else 0)
        passed_checks = len([c for c in context_checks if c['passed']])

        if total_checks > 0:
            result.confidence_score = passed_checks / total_checks

        result.compliant = len(result.issues) == 0

        # Build details string
        if result.compliant:
            result.details = f"Document compliant as {doc_type.value}. All context checks passed."
        else:
            result.details = f"Document has {len(result.issues)} issue(s): " + "; ".join(result.issues[:3])

        return result

    @classmethod
    def _perform_context_checks(
        cls,
        document_text: str,
        context: SwiftContext,
        doc_type: DocumentType
    ) -> List[Dict]:
        """Perform context-specific checks based on document type."""
        checks = []
        text_lower = document_text.lower()
        text_upper = document_text.upper()

        # Common checks for all documents

        # Check L/C reference
        if context.credit_number:
            lc_found = context.credit_number.lower() in text_lower
            checks.append({
                'check': 'L/C Reference',
                'expected': context.credit_number,
                'found': lc_found,
                'passed': lc_found,
                'issue': f"L/C reference '{context.credit_number}' not found in document" if not lc_found else None
            })

        # Document-specific checks
        if doc_type == DocumentType.COMMERCIAL_INVOICE:
            checks.extend(cls._check_commercial_invoice(document_text, context))

        elif doc_type == DocumentType.BILL_OF_LADING:
            checks.extend(cls._check_bill_of_lading(document_text, context))

        elif doc_type == DocumentType.CERTIFICATE_OF_ORIGIN:
            checks.extend(cls._check_certificate_of_origin(document_text, context))

        return checks

    @classmethod
    def _check_commercial_invoice(cls, text: str, context: SwiftContext) -> List[Dict]:
        """Specific checks for commercial invoice."""
        checks = []
        text_lower = text.lower()

        # Check beneficiary name
        if context.beneficiary:
            benef_name = context.beneficiary.split()[0].lower()  # First word
            found = benef_name in text_lower
            checks.append({
                'check': 'Beneficiary Name',
                'expected': context.beneficiary,
                'found': found,
                'passed': found,
                'issue': f"Beneficiary '{context.beneficiary}' not found" if not found else None
            })

        # Check applicant NIF
        if context.applicant_nif:
            found = context.applicant_nif in text
            checks.append({
                'check': 'Applicant NIF (Tax ID)',
                'expected': context.applicant_nif,
                'found': found,
                'passed': found,
                'issue': f"Applicant NIF '{context.applicant_nif}' not found" if not found else None
            })

        # Check currency
        if context.currency:
            found = context.currency.lower() in text_lower
            checks.append({
                'check': 'Currency',
                'expected': context.currency,
                'found': found,
                'passed': found,
                'issue': f"Currency '{context.currency}' not found" if not found else None
            })

        # Check for incoterms mention
        if context.incoterms:
            incoterm_code = context.incoterms.split()[0]  # e.g., "CPT"
            found = incoterm_code.lower() in text_lower
            checks.append({
                'check': 'Incoterms',
                'expected': context.incoterms,
                'found': found,
                'passed': found,
                'issue': f"Incoterms '{incoterm_code}' not found" if not found else None
            })

        return checks

    @classmethod
    def _check_bill_of_lading(cls, text: str, context: SwiftContext) -> List[Dict]:
        """Specific checks for Bill of Lading."""
        checks = []
        text_lower = text.lower()
        text_upper = text.upper()

        # Check port of loading
        if context.port_of_loading:
            port = context.port_of_loading.split()[-1].lower()  # Last word (usually port name)
            found = port in text_lower
            checks.append({
                'check': 'Port of Loading',
                'expected': context.port_of_loading,
                'found': found,
                'passed': found,
                'issue': f"Port of loading '{context.port_of_loading}' not found" if not found else None
            })

        # Check port of discharge
        if context.port_of_discharge:
            port = context.port_of_discharge.split()[-1].lower()
            found = port in text_lower
            checks.append({
                'check': 'Port of Discharge',
                'expected': context.port_of_discharge,
                'found': found,
                'passed': found,
                'issue': f"Port of discharge '{context.port_of_discharge}' not found" if not found else None
            })

        # Check for "On Board" notation
        on_board = 'ON BOARD' in text_upper or 'SHIPPED ON BOARD' in text_upper
        checks.append({
            'check': 'On Board Notation',
            'expected': 'ON BOARD',
            'found': on_board,
            'passed': on_board,
            'issue': "'On Board' notation not found" if not on_board else None
        })

        # Check freight paid
        freight_paid = 'FREIGHT PAID' in text_upper or 'FRET PAYE' in text_upper or 'PREPAID' in text_upper
        checks.append({
            'check': 'Freight Status',
            'expected': 'FREIGHT PAID/PREPAID',
            'found': freight_paid,
            'passed': freight_paid,
            'issue': "Freight paid indication not found" if not freight_paid else None
        })

        return checks

    @classmethod
    def _check_certificate_of_origin(cls, text: str, context: SwiftContext) -> List[Dict]:
        """Specific checks for Certificate of Origin."""
        checks = []
        text_lower = text.lower()

        # Check origin country
        if context.origin_country:
            found = context.origin_country.lower() in text_lower
            checks.append({
                'check': 'Origin Country',
                'expected': context.origin_country,
                'found': found,
                'passed': found,
                'issue': f"Origin country '{context.origin_country}' not found" if not found else None
            })

        # Check for Chamber of Commerce mention
        chamber_found = any(kw in text_lower for kw in ['chamber of commerce', 'chambre de commerce', 'chambre'])
        checks.append({
            'check': 'Chamber of Commerce',
            'expected': 'Chamber of Commerce signature/stamp',
            'found': chamber_found,
            'passed': chamber_found,
            'issue': "Chamber of Commerce indication not found" if not chamber_found else None
        })

        return checks

    @classmethod
    def _check_for_signature(cls, text: str) -> bool:
        """Check if document appears to have a signature."""
        signature_indicators = ['signed', 'signature', 'signé', 'signee', 'authorized']
        return any(ind in text.lower() for ind in signature_indicators)

    @classmethod
    def _check_for_stamp(cls, text: str) -> bool:
        """Check if document appears to have a stamp."""
        stamp_indicators = ['stamp', 'seal', 'cachet', 'tampon']
        return any(ind in text.lower() for ind in stamp_indicators)

    @classmethod
    def generate_compliance_report(
        cls,
        context: SwiftContext,
        required_docs: List[RequiredDocument],
        document_results: List[ComplianceResult]
    ) -> Dict:
        """
        Generate a comprehensive compliance report.

        Returns:
            Dict with full compliance analysis
        """
        # Track matched and unmatched requirements individually (not by type)
        matched_requirements = []
        missing_requirements = []

        for req in required_docs:
            if req.matched_by:
                matched_requirements.append({
                    "requirement_name": req.display_name,
                    "requirement_index": req.index,
                    "uploaded_file": req.matched_by,
                    "document_type": req.document_type.value
                })
            else:
                missing_requirements.append(req.display_name)

        # Track unmatched uploads (documents that didn't match any requirement)
        unmatched_uploads = [res.document_name for res in document_results if not res.is_required]

        # Calculate scores based on individual requirements, not types
        total_required = len(required_docs)
        total_matched = len(matched_requirements)
        quantitative_score = total_matched / total_required if total_required else 1.0

        qualitative_scores = [res.confidence_score for res in document_results if res.is_required]
        qualitative_score = sum(qualitative_scores) / len(qualitative_scores) if qualitative_scores else 0.0

        overall_score = (quantitative_score * 0.4) + (qualitative_score * 0.6)

        return {
            "credit_number": context.credit_number,
            "applicant": context.applicant,
            "beneficiary": context.beneficiary,
            "amount": f"{context.currency} {context.credit_amount}",

            "quantitative_analysis": {
                "required_documents_count": total_required,
                "provided_documents_count": len(document_results),
                "matched_count": total_matched,
                "matched_requirements": matched_requirements,
                "missing_documents": missing_requirements,
                "unmatched_uploads": unmatched_uploads,
                "score": round(quantitative_score * 100, 1)
            },

            "qualitative_analysis": {
                "documents_checked": len(document_results),
                "fully_compliant": len([r for r in document_results if r.compliant]),
                "with_issues": len([r for r in document_results if not r.compliant]),
                "score": round(qualitative_score * 100, 1)
            },

            "overall_score": round(overall_score * 100, 1),
            "overall_status": "COMPLIANT" if overall_score >= 0.8 else "REVIEW NEEDED" if overall_score >= 0.5 else "NON-COMPLIANT",

            "document_results": [
                {
                    "name": res.document_name,
                    "type": res.detected_type.value,
                    "is_required": res.is_required,
                    "matched_requirement_name": res.matched_requirement_name,
                    "matched_requirement_index": res.matched_requirement_index,
                    "compliant": res.compliant,
                    "confidence": round(res.confidence_score * 100, 1),
                    "issues": res.issues,
                    "context_checks": res.context_checks
                }
                for res in document_results
            ],

            "required_documents_list": [
                {
                    "type": doc.document_type.value,
                    "description": doc.description[:100],
                    "originals": doc.quantity_original,
                    "copies": doc.quantity_copies,
                    "must_be_signed": doc.must_be_signed,
                    "must_be_stamped": doc.must_be_stamped,
                    "issued_by": doc.issued_by
                }
                for doc in required_docs
            ]
        }
