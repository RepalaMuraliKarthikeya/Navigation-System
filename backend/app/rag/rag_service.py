import asyncio
from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter
from backend.app.config.config import get_settings
from backend.app.utils.logging import get_logger
from backend.app.rag.document_loader import DocumentLoader
from backend.app.rag.vector_store import VectorStoreManager

logger = get_logger("backend.rag.rag_service")

class RAGService:
    """
    RAG coordinator that handles document chunking, calls vector store utilities, 
    and offloads CPU-bound indexing/search routines to background threads to prevent 
    blocking FastAPI's primary event loop.
    """
    def __init__(self) -> None:
        self.settings = get_settings()
        self.vector_store_manager = VectorStoreManager()
        
        # Configure splitting strategies for document segmentation
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.settings.CHUNK_SIZE,
            chunk_overlap=self.settings.CHUNK_OVERLAP,
            length_function=len,
            is_separator_regex=False
        )

    async def ingest_file(self, file_name: str, content: bytes) -> Dict[str, Any]:
        """
        Parses, splits, embeds, and indexes file contents.
        Uses asyncio.to_thread to run CPU-bound parsing and vector additions asynchronously.
        """
        logger.info("Initializing ingestion workflow for: %s", file_name)
        
        # Perform parsing in a thread pool
        documents = await asyncio.to_thread(DocumentLoader.load_bytes, content, file_name)
        
        # Split documents into semantic chunks
        chunks = await asyncio.to_thread(self.text_splitter.split_documents, documents)
        logger.info("Segmented %s into %d chunks.", file_name, len(chunks))
        
        # Append pagination/chunk indexing metadata for easier citation mapping
        for idx, chunk in enumerate(chunks):
            chunk.metadata["chunk_index"] = idx
            
        # Write to FAISS index (CPU-heavy & API calls to OpenAI embedding models) in thread pool
        await asyncio.to_thread(self.vector_store_manager.add_documents, chunks)
        
        total_vectors = await asyncio.to_thread(self.vector_store_manager.get_document_count)
        
        return {
            "file_name": file_name,
            "chunks_count": len(chunks),
            "total_vectors": total_vectors
        }

    async def search_knowledge_base(self, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
        """
        Performs semantic similarity query on FAISS.
        Uses asyncio.to_thread to run vector search asynchronously.
        """
        logger.info("Running semantic search for query: '%s' (top_k=%d)", query, top_k)
        
        # Perform similarity lookup in a thread pool
        results = await asyncio.to_thread(
            self.vector_store_manager.similarity_search, query, top_k
        )
        
        formatted_results = []
        for doc, score in results:
            formatted_results.append({
                "content": doc.page_content,
                # In FAISS, L2 distance score is returned. Lower means more similar.
                "similarity_score": float(score),
                "metadata": doc.metadata
            })
            
        return formatted_results

    def get_status(self) -> Dict[str, Any]:
        """
        Retrieves database status metadata.
        """
        return {
            "document_count": self.vector_store_manager.get_document_count(),
            "vector_db_dir": self.settings.VECTOR_DB_DIR,
            "chunk_size": self.settings.CHUNK_SIZE,
            "chunk_overlap": self.settings.CHUNK_OVERLAP
        }
