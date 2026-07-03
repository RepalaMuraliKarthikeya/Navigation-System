import os
import threading
from typing import List, Tuple
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document
from backend.app.config.config import get_settings
from backend.app.utils.logging import get_logger

logger = get_logger("backend.rag.vector_store")

class VectorStoreManager:
    """
    Manages local FAISS vector storage, including embedding generation, 
    index persistence to disk, and similarity search queries.
    """
    def __init__(self) -> None:
        self.settings = get_settings()
        self._db = None
        self._lock = threading.Lock()
        
        # Configure embedding model. Uses a fallback key if not set to prevent startup crashes.
        api_key = self.settings.OPENAI_API_KEY if self.settings.has_openai_credentials else "dummy-key"
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=api_key,
            model=self.settings.OPENAI_EMBEDDING_MODEL
        )

    def _ensure_db_loaded(self) -> None:
        """
        Thread-safe check to load the FAISS index from disk or keep it in memory.
        """
        with self._lock:
            if self._db is not None:
                return

            db_dir = self.settings.VECTOR_DB_DIR
            index_file = os.path.join(db_dir, "index.faiss")
            
            if os.path.exists(index_file):
                logger.info("Loading existing FAISS index from directory: %s", db_dir)
                try:
                    self._db = FAISS.load_local(
                        folder_path=db_dir,
                        embeddings=self.embeddings,
                        allow_dangerous_deserialization=True  # Required for loading pickle metadata
                    )
                    logger.info("FAISS index loaded successfully with %d vectors.", self._db.index.ntotal)
                except Exception as e:
                    logger.error("Failed to load local FAISS database: %s", str(e), exc_info=True)
                    raise RuntimeError(f"FAISS loader error: {str(e)}") from e
            else:
                logger.info("No index.faiss file found in %s. Ready to initialize new vector database.", db_dir)
                self._db = None

    def add_documents(self, documents: List[Document]) -> None:
        """
        Appends chunks to the FAISS index and persists it to disk.
        """
        self._ensure_db_loaded()
        
        if not documents:
            logger.warning("No documents provided to index.")
            return

        # Ensure API key is configured
        if not self.settings.has_openai_credentials:
            raise ValueError("Cannot generate embeddings: OPENAI_API_KEY is not configured in environment.")

        with self._lock:
            db_dir = self.settings.VECTOR_DB_DIR
            if self._db is None:
                logger.info("Creating new FAISS database with %d chunks...", len(documents))
                self._db = FAISS.from_documents(documents, self.embeddings)
            else:
                logger.info("Appending %d chunks to existing FAISS database...", len(documents))
                self._db.add_documents(documents)
            
            # Persist to disk
            os.makedirs(db_dir, exist_ok=True)
            self._db.save_local(db_dir)
            logger.info("FAISS index successfully saved to disk in %s", db_dir)

    def similarity_search(self, query: str, k: int = 4) -> List[Tuple[Document, float]]:
        """
        Performs semantic similarity search and returns matching documents with similarity scores.
        
        Args:
            query: Question or search term.
            k: Number of nearest-neighbor chunks to return.
            
        Returns:
            A list of tuples: (Document, score). In FAISS L2 search, lower score indicates 
            higher similarity.
        """
        self._ensure_db_loaded()
        
        if self._db is None:
            logger.warning("Similarity search attempted, but FAISS index is empty.")
            return []

        if not self.settings.has_openai_credentials:
            raise ValueError("Cannot query embeddings: OPENAI_API_KEY is not configured in environment.")

        # FAISS search returns Document object and L2 distance score
        return self._db.similarity_search_with_score(query, k=k)

    def get_document_count(self) -> int:
        """
        Returns the current number of indexed text chunks.
        """
        self._ensure_db_loaded()
        if self._db is None:
            return 0
        return self._db.index.ntotal
