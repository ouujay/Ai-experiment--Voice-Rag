"""
File processing service for VoiceRAG
Extracts text from PDF, DOCX, and PPTX files
"""
from typing import List, Tuple
from pathlib import Path
import PyPDF2
from docx import Document
from pptx import Presentation
from langchain.text_splitter import RecursiveCharacterTextSplitter


class FileProcessor:
    """
    Process and extract text from various file types
    Supports: PDF, DOCX, PPTX
    """

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize file processor

        Args:
            chunk_size: Size of text chunks (characters)
            chunk_overlap: Overlap between chunks (characters)
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", " ", ""]
        )

    def extract_text_from_pdf(self, file_path: str) -> str:
        """
        Extract text from PDF file

        Args:
            file_path: Path to PDF file

        Returns:
            Extracted text content
        """
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                num_pages = len(pdf_reader.pages)

                for page_num in range(num_pages):
                    page = pdf_reader.pages[page_num]
                    text += page.extract_text() + "\n\n"

            return text.strip()

        except Exception as e:
            raise Exception(f"Error extracting text from PDF: {str(e)}")

    def extract_text_from_docx(self, file_path: str) -> str:
        """
        Extract text from DOCX file

        Args:
            file_path: Path to DOCX file

        Returns:
            Extracted text content
        """
        try:
            doc = Document(file_path)
            text = ""

            # Extract text from paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text += paragraph.text + "\n\n"

            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join([cell.text.strip() for cell in row.cells])
                    if row_text.strip():
                        text += row_text + "\n"
                text += "\n"

            return text.strip()

        except Exception as e:
            raise Exception(f"Error extracting text from DOCX: {str(e)}")

    def extract_text_from_pptx(self, file_path: str) -> str:
        """
        Extract text from PPTX file

        Args:
            file_path: Path to PPTX file

        Returns:
            Extracted text content
        """
        try:
            prs = Presentation(file_path)
            text = ""

            for slide_num, slide in enumerate(prs.slides, 1):
                text += f"--- Slide {slide_num} ---\n\n"

                # Extract text from shapes
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        text += shape.text + "\n"

                    # Extract text from tables in slides
                    if shape.has_table:
                        for row in shape.table.rows:
                            row_text = " | ".join([cell.text.strip() for cell in row.cells])
                            if row_text.strip():
                                text += row_text + "\n"

                # Extract notes
                if slide.has_notes_slide:
                    notes = slide.notes_slide.notes_text_frame.text
                    if notes.strip():
                        text += f"\nNotes: {notes}\n"

                text += "\n"

            return text.strip()

        except Exception as e:
            raise Exception(f"Error extracting text from PPTX: {str(e)}")

    def extract_text(self, file_path: str, file_type: str) -> str:
        """
        Extract text from file based on file type

        Args:
            file_path: Path to file
            file_type: File type ('pdf', 'docx', 'pptx')

        Returns:
            Extracted text content
        """
        file_type = file_type.lower()

        if file_type == 'pdf':
            return self.extract_text_from_pdf(file_path)
        elif file_type == 'docx':
            return self.extract_text_from_docx(file_path)
        elif file_type == 'pptx':
            return self.extract_text_from_pptx(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")

    def chunk_text(self, text: str) -> List[str]:
        """
        Split text into chunks for embedding

        Args:
            text: Text to chunk

        Returns:
            List of text chunks
        """
        chunks = self.text_splitter.split_text(text)
        return chunks

    def process_file(self, file_path: str, file_type: str) -> Tuple[str, List[str]]:
        """
        Complete file processing pipeline:
        1. Extract text
        2. Chunk text

        Args:
            file_path: Path to file
            file_type: File type ('pdf', 'docx', 'pptx')

        Returns:
            Tuple of (full_text, chunks)
        """
        # Extract text
        full_text = self.extract_text(file_path, file_type)

        if not full_text or len(full_text) < 10:
            raise ValueError("No meaningful text extracted from file")

        # Chunk text
        chunks = self.chunk_text(full_text)

        return full_text, chunks


# Global instance
file_processor = FileProcessor()
