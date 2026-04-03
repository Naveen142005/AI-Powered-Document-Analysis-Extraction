import logging
from fastapi import APIRouter, Depends

from src.services.analyzer import analyse_document_text
from src.models.schemas import DocumentRequest, DocumentResponse
from src.core.security import verify_api_key
from src.services.extractor import extract_raw_text
# from src.services.analyzer import analyze_document_text

logger = logging.getLogger(__name__)

# Initialize router with a prefix and tags for Swagger UI documentation
router = APIRouter(
    prefix="/api",
    tags=["Document Processing"]
)

@router.post("/document-analyze", response_model=DocumentResponse)
async def analyze_document(request: DocumentRequest, api_key: str = Depends(verify_api_key)):
    """
    Main Endpoint: Decodes Base64, Extracts Text, and runs AI Analysis.
    """
    logger.info(f"Processing request for file: {request.fileName} ({request.fileType})")
    
    try:
        # Step 1: Extract Text
        logger.info("Starting text extraction phase...")
        raw_text = extract_raw_text(request.fileType, request.fileBase64)
        
        if not raw_text.strip():
            logger.warning("Extraction resulted in empty text.")
            return DocumentResponse(
                status="error",
                fileName=request.fileName,
                error_message="No readable text found in document."
            )

        # Step 2: AI Analysis
        logger.info("Starting AI analysis phase...")
        ai_results = await analyse_document_text(raw_text)
        
        # Step 3: Success Response
        return DocumentResponse(
            status="success",
            fileName=request.fileName,
            summary=ai_results.get("summary", ""),
            entities=ai_results.get("entities", {}),
            sentiment=ai_results.get("sentiment", "Neutral")
        )

    except Exception as e:
        logger.error(f"Processing failed for {request.fileName}: {str(e)}")
        return DocumentResponse(
            status="error",
            fileName=request.fileName,
            error_message=str(e)
        )