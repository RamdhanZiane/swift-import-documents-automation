"""
Document Classification Agent using LangGraph and Gemini 2.5 Flash.

This module provides an AI-powered document classification system that uses
Google's Gemini 2.5 Flash model to intelligently classify trade finance documents.
"""

import os
from typing import TypedDict, List, Optional, Tuple
from enum import Enum
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from langgraph.graph import StateGraph, END
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field


class DocumentType(str, Enum):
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


class ClassificationResult(BaseModel):
    """Result of document classification."""
    document_type: str = Field(description="The classified document type")
    confidence: float = Field(description="Confidence score between 0 and 1")
    reasoning: str = Field(description="Brief explanation of why this classification was chosen")
    key_indicators: List[str] = Field(description="Key phrases or indicators found in the document")


class AgentState(TypedDict):
    """State for the classification agent."""
    document_text: str
    document_name: str
    extracted_features: Optional[dict]
    classification_result: Optional[ClassificationResult]
    error: Optional[str]


# System prompt for the classification agent
CLASSIFICATION_SYSTEM_PROMPT = """You are an expert trade finance document classifier specializing in Letters of Credit (L/C) documentation.

Your task is to classify documents into one of the following categories:

1. COMMERCIAL_INVOICE (commercial_invoice)
   - Contains: Invoice number, seller/buyer details, itemized goods, prices, total amount
   - Keywords: "facture commerciale", "commercial invoice", "invoice", "factura", "total", "unit price"

2. BILL_OF_LADING (bill_of_lading)
   - Contains: Shipping details, consignee, notify party, port of loading/discharge, vessel name
   - Keywords: "connaissement", "bill of lading", "B/L", "shipper", "consignee", "on board", "freight"

3. CERTIFICATE_OF_ORIGIN (certificate_of_origin)
   - Contains: Origin country declaration, chamber of commerce stamp, goods description
   - Keywords: "certificat d'origine", "certificate of origin", "country of origin", "chambre de commerce"

4. PACKING_LIST (packing_list)
   - Contains: Package details, weights, dimensions, item quantities per package
   - Keywords: "liste de colisage", "packing list", "gross weight", "net weight", "cartons", "packages"

5. CERTIFICATE_OF_ANALYSIS (certificate_of_analysis)
   - Contains: Laboratory analysis results, test methods, specifications, batch numbers
   - Keywords: "certificat d'analyse", "certificate of analysis", "laboratory", "test results", "specifications"

6. PHYTOSANITARY_CERTIFICATE (phytosanitary_certificate)
   - Contains: Plant health inspection, treatment details, pest-free declaration
   - Keywords: "phytosanitaire", "phytosanitary", "plant health", "inspection", "fumigation"

7. CERTIFICATE_OF_CONFORMITY (certificate_of_conformity)
   - Contains: Standards compliance declaration, quality certification
   - Keywords: "certificat de conformité", "certificate of conformity", "standards", "compliance"

8. SANITARY_CERTIFICATE (sanitary_certificate)
   - Contains: Health/hygiene certification, food safety declaration
   - Keywords: "certificat sanitaire", "sanitary certificate", "health certificate", "fit for human consumption"

9. INSURANCE_CERTIFICATE (insurance_certificate)
   - Contains: Insurance policy details, coverage, insured value, risks covered
   - Keywords: "assurance", "insurance", "policy", "coverage", "insured value", "CIF"

10. INSPECTION_CERTIFICATE (inspection_certificate)
    - Contains: Pre-shipment inspection results, quality verification
    - Keywords: "certificat d'inspection", "inspection certificate", "SGS", "Bureau Veritas"

11. WEIGHT_CERTIFICATE (weight_certificate)
    - Contains: Official weight measurements, weighing authority
    - Keywords: "certificat de poids", "weight certificate", "gross weight", "net weight", "weighing"

12. BENEFICIARY_ATTESTATION (beneficiary_attestation)
    - Contains: Beneficiary's declaration/certification about specific matters
    - Keywords: "attestation", "certifie", "declare", "beneficiary certifies"

13. DRAFT (draft)
    - Contains: Bill of exchange, payment terms, drawer/drawee
    - Keywords: "traite", "draft", "bill of exchange", "pay to the order of"

14. OTHER (other)
    - Documents that DON'T MATCH any of the above categories
    - Use this when: document is unclear, unrelated to trade finance, internal memo, email, or any non-standard document
    - THIS MEANS: "No match found" - the document does not correspond to any known trade document type

Analyze the document text carefully, considering both French and English terminology (common in international trade).
Look for structural elements, headers, and key phrases that indicate document type.

IMPORTANT: When classifying as "other", your reasoning MUST explicitly state that the document does not match any required trade document type.
"""


class DocumentClassifierAgent:
    """Agent for classifying trade finance documents using Gemini 2.5 Flash."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the classification agent.

        Args:
            api_key: Google API key. If not provided, uses GOOGLE_API_KEY env variable.
        """
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            raise ValueError("Google API key is required. Set GOOGLE_API_KEY environment variable or pass api_key parameter.")

        # Initialize the Gemini model
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=self.api_key,
            temperature=0.1,  # Low temperature for consistent classification
        )

        # Build the agent graph
        self.graph = self._build_graph()

    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow for document classification."""

        # Create the graph
        workflow = StateGraph(AgentState)

        # Add nodes
        workflow.add_node("extract_features", self._extract_features)
        workflow.add_node("classify", self._classify_document)
        workflow.add_node("validate", self._validate_classification)

        # Set entry point
        workflow.set_entry_point("extract_features")

        # Add edges
        workflow.add_edge("extract_features", "classify")
        workflow.add_edge("classify", "validate")
        workflow.add_edge("validate", END)

        return workflow.compile()

    def _extract_features(self, state: AgentState) -> AgentState:
        """Extract key features from the document text."""
        document_text = state["document_text"]

        # Truncate very long documents to fit context window
        max_chars = 15000
        if len(document_text) > max_chars:
            # Take beginning and end of document
            document_text = document_text[:max_chars//2] + "\n...[truncated]...\n" + document_text[-max_chars//2:]

        extraction_prompt = f"""Analyze this document and extract key features that would help classify it.

Document text:
---
{document_text}
---

Extract and return in this format:
- Document headers/titles found
- Key terminology (both French and English)
- Parties mentioned (buyer, seller, shipper, consignee, etc.)
- Numbers/amounts/dates present
- Any official stamps or certifications mentioned
- Structure indicators (tables, lists, declarations)

Be concise but thorough."""

        try:
            response = self.llm.invoke([
                SystemMessage(content="You are a document analysis expert. Extract key features from documents."),
                HumanMessage(content=extraction_prompt)
            ])

            state["extracted_features"] = {
                "analysis": response.content,
                "text_length": len(state["document_text"]),
                "truncated": len(state["document_text"]) > max_chars
            }
        except Exception as e:
            state["error"] = f"Feature extraction failed: {str(e)}"
            state["extracted_features"] = {"error": str(e)}

        return state

    def _classify_document(self, state: AgentState) -> AgentState:
        """Classify the document based on extracted features."""

        if state.get("error"):
            # If there was an error in feature extraction, try direct classification
            pass

        document_text = state["document_text"]
        features = state.get("extracted_features", {})

        # Truncate for classification
        max_chars = 10000
        if len(document_text) > max_chars:
            document_text = document_text[:max_chars//2] + "\n...[truncated]...\n" + document_text[-max_chars//2:]

        classification_prompt = f"""Based on the document analysis, classify this document.

Document name: {state.get('document_name', 'Unknown')}

Extracted features:
{features.get('analysis', 'No features extracted')}

Document text (for reference):
---
{document_text[:5000]}
---

Classify this document into ONE of these types:
- commercial_invoice
- bill_of_lading
- certificate_of_origin
- packing_list
- certificate_of_analysis
- phytosanitary_certificate
- certificate_of_conformity
- sanitary_certificate
- insurance_certificate
- inspection_certificate
- weight_certificate
- beneficiary_attestation
- draft
- other

IMPORTANT CLASSIFICATION RULES:
1. BE STRICT: Only classify a document if you are HIGHLY CONFIDENT (>80%) it matches a specific type.
2. USE "other" FREELY: If the document doesn't clearly match a known type, classify it as "other". It's better to say "other" than to force a wrong match.
3. LOW CONFIDENCE = OTHER: If your confidence would be below 0.6, classify as "other" instead.
4. UNKNOWN DOCUMENTS: Random files, emails, internal memos, or unclear documents should be "other".
5. DON'T FORCE MATCHES: Not every uploaded document will match a trade finance document type. That's expected.

Respond in this exact JSON format:
{{
    "document_type": "<type from list above>",
    "confidence": <number between 0.0 and 1.0>,
    "reasoning": "<brief explanation>",
    "key_indicators": ["<indicator1>", "<indicator2>", ...]
}}

Only respond with the JSON, no other text."""

        try:
            response = self.llm.invoke([
                SystemMessage(content=CLASSIFICATION_SYSTEM_PROMPT),
                HumanMessage(content=classification_prompt)
            ])

            # Parse the response
            import json
            response_text = response.content.strip()

            # Handle markdown code blocks
            if response_text.startswith("```"):
                lines = response_text.split("\n")
                response_text = "\n".join(lines[1:-1])

            result = json.loads(response_text)

            # If classified as OTHER, make the reasoning explicit about no match
            reasoning = result["reasoning"]
            if result["document_type"] == "other":
                reasoning = f"NO MATCH FOUND: {reasoning}. This document does not correspond to any standard trade finance document type required by the L/C."

            state["classification_result"] = ClassificationResult(
                document_type=result["document_type"],
                confidence=float(result["confidence"]),
                reasoning=reasoning,
                key_indicators=result.get("key_indicators", [])
            )

        except json.JSONDecodeError as e:
            state["error"] = f"Failed to parse classification response: {str(e)}"
            # Fallback to OTHER
            state["classification_result"] = ClassificationResult(
                document_type="other",
                confidence=0.3,
                reasoning="Failed to parse AI response",
                key_indicators=[]
            )
        except Exception as e:
            state["error"] = f"Classification failed: {str(e)}"
            state["classification_result"] = ClassificationResult(
                document_type="other",
                confidence=0.3,
                reasoning=f"Classification error: {str(e)}",
                key_indicators=[]
            )

        return state

    def _validate_classification(self, state: AgentState) -> AgentState:
        """Validate and potentially adjust the classification."""

        result = state.get("classification_result")
        if not result:
            state["classification_result"] = ClassificationResult(
                document_type="other",
                confidence=0.3,
                reasoning="No classification result available",
                key_indicators=[]
            )
            return state

        # Validate document type is in allowed list
        valid_types = [dt.value for dt in DocumentType]
        if result.document_type not in valid_types:
            # Try to match partial
            for vt in valid_types:
                if vt in result.document_type.lower() or result.document_type.lower() in vt:
                    result.document_type = vt
                    break
            else:
                result.document_type = "other"

        # Ensure confidence is in valid range
        result.confidence = max(0.0, min(1.0, result.confidence))

        state["classification_result"] = result
        return state

    def classify(self, document_text: str, document_name: str = "Unknown") -> Tuple[DocumentType, float, str]:
        """
        Classify a document.

        Args:
            document_text: The extracted text from the document
            document_name: Optional name of the document file

        Returns:
            Tuple of (DocumentType, confidence_score, reasoning)
        """
        initial_state: AgentState = {
            "document_text": document_text,
            "document_name": document_name,
            "extracted_features": None,
            "classification_result": None,
            "error": None
        }

        # Run the graph
        final_state = self.graph.invoke(initial_state)

        result = final_state.get("classification_result")
        if result:
            doc_type = DocumentType(result.document_type)
            return doc_type, result.confidence, result.reasoning
        else:
            return DocumentType.OTHER, 0.3, "Classification failed"


# Singleton instance for reuse
_classifier_instance: Optional[DocumentClassifierAgent] = None


def get_classifier() -> Optional[DocumentClassifierAgent]:
    """Get or create the classifier instance."""
    global _classifier_instance

    if _classifier_instance is None:
        api_key = os.getenv("GOOGLE_API_KEY")
        if api_key:
            try:
                _classifier_instance = DocumentClassifierAgent(api_key)
                print("Document classifier agent initialized with Gemini 2.5 Flash")
            except Exception as e:
                print(f"Failed to initialize document classifier agent: {e}")
                return None
        else:
            print("GOOGLE_API_KEY not set - document classifier agent not available")
            return None

    return _classifier_instance


def classify_document_with_agent(document_text: str, document_name: str = "Unknown") -> Tuple[DocumentType, float, str]:
    """
    Classify a document using the AI agent.

    Falls back to keyword-based classification if agent is not available.

    Args:
        document_text: The extracted text from the document
        document_name: Optional name of the document file

    Returns:
        Tuple of (DocumentType, confidence_score, reasoning)
    """
    classifier = get_classifier()

    if classifier:
        try:
            return classifier.classify(document_text, document_name)
        except Exception as e:
            print(f"Agent classification failed, falling back to keyword-based: {e}")

    # Fallback to keyword-based classification
    return _keyword_based_classification(document_text)


def _keyword_based_classification(document_text: str) -> Tuple[DocumentType, float, str]:
    """Fallback keyword-based classification."""
    text_lower = document_text.lower()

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

    scores = {}
    for doc_type, keywords in DOCUMENT_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in text_lower)
        if score > 0:
            scores[doc_type] = score

    if not scores:
        return DocumentType.OTHER, 0.3, "No matching keywords found"

    best_type = max(scores, key=scores.get)
    confidence = min(scores[best_type] / 3, 1.0)

    return best_type, confidence, f"Keyword match (fallback): found {scores[best_type]} matching keywords"
