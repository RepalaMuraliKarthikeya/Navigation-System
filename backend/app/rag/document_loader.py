import io
from typing import List
from langchain_core.documents import Document
from backend.app.utils.logging import get_logger

logger = get_logger("backend.rag.document_loader")

class DocumentLoader:
    """
    Parses document contents from byte streams (uploaded files) into standard 
    LangChain Document structures. Supports PDF, DOCX, TXT, and MD formats.
    """

    @staticmethod
    def load_bytes(content: bytes, file_name: str) -> List[Document]:
        """
        Loads document content from raw bytes, determining the parsing strategy 
        from the file extension.
        
        Args:
            content: Raw file contents in bytes.
            file_name: Name of the file, used for extension sniffing and metadata.
            
        Returns:
            A list containing a single LangChain Document object containing 
            all extracted text and basic source metadata.
        """
        ext = file_name.split(".")[-1].lower() if "." in file_name else ""
        text = ""

        logger.info("Parsing document %s (detected extension: %s, size: %d bytes)", file_name, ext, len(content))

        try:
            if ext == "pdf":
                text = DocumentLoader._parse_pdf(content)
            elif ext == "docx":
                text = DocumentLoader._parse_docx(content)
            elif ext in ("txt", "md"):
                text = DocumentLoader._parse_text(content)
            else:
                raise ValueError(f"Unsupported file format: .{ext}")
        except Exception as e:
            logger.error("Failed to parse document %s: %s", file_name, str(e), exc_info=True)
            raise ValueError(f"Failed to parse .{ext} file: {str(e)}") from e

        if not text.strip():
            logger.warning("Extracted text for file %s is empty", file_name)

        # Build metadata dictionary for citation support
        metadata = {
            "source": file_name,
            "file_type": ext,
            "char_count": len(text)
        }

        return [Document(page_content=text, metadata=metadata)]

    @staticmethod
    def _parse_pdf(content: bytes) -> str:
        """
        Extracts text from PDF page-by-page in memory using pypdf.
        """
        import pypdf
        pdf_reader = pypdf.PdfReader(io.BytesIO(content))
        text_parts = []
        for i, page in enumerate(pdf_reader.pages):
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        return "\n\n".join(text_parts)

    @staticmethod
    def _parse_docx(content: bytes) -> str:
        """
        Extracts text from DOCX in memory using docx2txt.
        """
        import docx2txt
        # docx2txt.process accepts a file-like object
        text = docx2txt.process(io.BytesIO(content))
        return text

    @staticmethod
    def _parse_text(content: bytes) -> str:
        """
        Decodes plain text or markdown files from raw UTF-8 bytes.
        """
        return content.decode("utf-8", errors="ignore")
