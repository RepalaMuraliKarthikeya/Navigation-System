from fastapi import APIRouter, UploadFile, File, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Dict, Any

from backend.app.rag.rag_service import RAGService
from backend.app.utils.logging import get_logger

logger = get_logger("backend.api.rag_endpoints")

router = APIRouter(prefix="/rag", tags=["RAG / Knowledge Base"])
rag_service = RAGService()

# ------------------------------------------------------------------------------
# Pydantic Schemas
# ------------------------------------------------------------------------------
class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Question or keyword string to search for")
    top_k: int = Field(default=4, ge=1, le=20, description="Maximum number of relevant chunks to retrieve")

class SearchResultItem(BaseModel):
    content: str = Field(..., description="Text content of the retrieved chunk")
    similarity_score: float = Field(..., description="L2 distance metric from FAISS database")
    metadata: Dict[str, Any] = Field(..., description="Chunk source details and parameters")

class QueryResponse(BaseModel):
    query: str = Field(..., description="The query that was executed")
    results: List[SearchResultItem] = Field(..., description="List of relevant retrieved chunks")

class StatusResponse(BaseModel):
    document_count: int = Field(..., description="Total number of vectors in the database")
    vector_db_dir: str = Field(..., description="Local directory where the FAISS index files reside")
    chunk_size: int = Field(..., description="Configured token/character size of chunks")
    chunk_overlap: int = Field(..., description="Configured token/character overlap size")

# ------------------------------------------------------------------------------
# API Routes
# ------------------------------------------------------------------------------
@router.post(
    "/upload", 
    status_code=status.HTTP_201_CREATED,
    summary="Upload and ingest a document",
    description="Supports PDF, DOCX, TXT, and Markdown files. Extracts text, chunks it, embeds it, and stores it in FAISS."
)
async def upload_document(file: UploadFile = File(...)):
    # Validate extension
    file_name = file.filename
    ext = file_name.split(".")[-1].lower() if "." in file_name else ""
    allowed_extensions = {"pdf", "docx", "txt", "md"}
    
    if ext not in allowed_extensions:
        logger.warning("Upload rejected: Unsupported file format '.%s' for '%s'", ext, file_name)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format: '.{ext}'. Supported types: PDF, DOCX, TXT, MD"
        )
        
    try:
        # Read the file contents into memory
        content = await file.read()
        
        # Hand off to the RAG service for ingestion
        result = await rag_service.ingest_file(file_name=file_name, content=content)
        logger.info("Successfully ingested document: %s", file_name)
        return {
            "message": f"Successfully ingested {file_name}",
            "details": result
        }
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err)
        )
    except Exception as exc:
        logger.error("Unhandled ingestion failure for %s: %s", file_name, str(exc), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to ingest document: {str(exc)}"
        )

@router.post(
    "/query", 
    response_model=QueryResponse,
    summary="Query the knowledge base",
    description="Executes a semantic similarity search on the FAISS database and returns matching document segments."
)
async def query_knowledge_base(request: QueryRequest):
    try:
        results = await rag_service.search_knowledge_base(query=request.query, top_k=request.top_k)
        return QueryResponse(query=request.query, results=results)
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err)
        )
    except Exception as exc:
        logger.error("Query lookup failure: %s", str(exc), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to query knowledge base: {str(exc)}"
        )

@router.get(
    "/status", 
    response_model=StatusResponse,
    summary="Get database indexing status",
    description="Returns vector database metadata such as vector counts and local file paths."
)
async def get_database_status():
    try:
        status_info = rag_service.get_status()
        return StatusResponse(**status_info)
    except Exception as exc:
        logger.error("Failed to retrieve database status: %s", str(exc), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to read database state: {str(exc)}"
        )
