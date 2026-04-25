"""Document loader for various file formats."""

from typing import List, Tuple
from pathlib import Path
import pypdf


class DocumentLoader:
    """Load and process documents from various formats."""

    @staticmethod
    def load_pdf(file_path: str) -> List[str]:
        """Load text from a PDF file and split into chunks."""
        chunks = []
        with open(file_path, "rb") as f:
            pdf_reader = pypdf.PdfReader(f)
            for page in pdf_reader.pages:
                text = page.extract_text()
                if text.strip():
                    chunks.append(text.strip())
        return chunks

    @staticmethod
    def load_text(file_path: str) -> List[str]:
        """Load text from a plain text file."""
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()
        return [text.strip()] if text.strip() else []

    @staticmethod
    def load_markdown(file_path: str) -> List[str]:
        """Load text from a Markdown file."""
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()
        # Split by headers for better chunking
        chunks = []
        current_chunk = []
        for line in text.split("\n"):
            if line.startswith("#") and current_chunk:
                chunks.append("\n".join(current_chunk))
                current_chunk = []
            current_chunk.append(line)
        if current_chunk:
            chunks.append("\n".join(current_chunk))
        return [c.strip() for c in chunks if c.strip()]

    @staticmethod
    def chunk_text(
        text: str,
        chunk_size: int = 500,
        overlap: int = 50,
    ) -> List[str]:
        """Split text into overlapping chunks."""
        words = text.split()
        chunks = []
        for i in range(0, len(words), chunk_size - overlap):
            chunk = " ".join(words[i : i + chunk_size])
            chunks.append(chunk)
        return chunks

    @classmethod
    def load_file(cls, file_path: str) -> Tuple[List[str], str]:
        """Load a file and return chunks and the detected format."""
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".pdf":
            chunks = cls.load_pdf(file_path)
            format_type = "pdf"
        elif suffix == ".md":
            chunks = cls.load_markdown(file_path)
            format_type = "markdown"
        elif suffix in [".txt", ".text"]:
            chunks = cls.load_text(file_path)
            format_type = "text"
        else:
            # Try to read as text
            try:
                chunks = cls.load_text(file_path)
                format_type = "text"
            except Exception:
                raise ValueError(f"Unsupported file format: {suffix}")

        return chunks, format_type
