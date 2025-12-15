# file_processor.py - PDF and Image Processing for Invoices
# Handles multiple file formats and OCR

import os
import io
from pathlib import Path
from typing import List, Optional, Tuple
from dataclasses import dataclass

# =============================================================================
# FILE PROCESSING
# =============================================================================

@dataclass
class ProcessedFile:
    """Result of processing a file."""
    filename: str
    file_type: str
    text: str
    page_count: int = 1
    success: bool = True
    error: str = ""


class FileProcessor:
    """
    Process various file formats and extract text.
    Supports: PDF, images (PNG, JPG, TIFF), and text files.
    """

    SUPPORTED_EXTENSIONS = {
        '.pdf': 'pdf',
        '.png': 'image',
        '.jpg': 'image',
        '.jpeg': 'image',
        '.tiff': 'image',
        '.tif': 'image',
        '.bmp': 'image',
        '.txt': 'text',
    }

    def __init__(self, use_ocr: bool = True):
        """
        Initialize file processor.

        Args:
            use_ocr: Whether to use OCR for images and scanned PDFs
        """
        self.use_ocr = use_ocr
        self._check_dependencies()

    def _check_dependencies(self):
        """Check which processing libraries are available."""
        self.has_pypdf = False
        self.has_pdfplumber = False
        self.has_pytesseract = False
        self.has_pillow = False
        self.has_pdf2image = False

        try:
            import PyPDF2
            self.has_pypdf = True
        except ImportError:
            pass

        try:
            import pdfplumber
            self.has_pdfplumber = True
        except ImportError:
            pass

        try:
            import pytesseract
            self.has_pytesseract = True
        except ImportError:
            pass

        try:
            from PIL import Image
            self.has_pillow = True
        except ImportError:
            pass

        try:
            import pdf2image
            self.has_pdf2image = True
        except ImportError:
            pass

    def process_file(self, file_path: str) -> ProcessedFile:
        """
        Process a single file and extract text.

        Args:
            file_path: Path to the file

        Returns:
            ProcessedFile with extracted text
        """
        path = Path(file_path)

        if not path.exists():
            return ProcessedFile(
                filename=path.name,
                file_type="unknown",
                text="",
                success=False,
                error=f"File not found: {file_path}"
            )

        ext = path.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            return ProcessedFile(
                filename=path.name,
                file_type="unknown",
                text="",
                success=False,
                error=f"Unsupported file type: {ext}"
            )

        file_type = self.SUPPORTED_EXTENSIONS[ext]

        try:
            if file_type == 'pdf':
                text, page_count = self._process_pdf(file_path)
            elif file_type == 'image':
                text, page_count = self._process_image(file_path)
            elif file_type == 'text':
                text, page_count = self._process_text(file_path)
            else:
                raise ValueError(f"Unknown file type: {file_type}")

            return ProcessedFile(
                filename=path.name,
                file_type=file_type,
                text=text,
                page_count=page_count,
                success=True
            )

        except Exception as e:
            return ProcessedFile(
                filename=path.name,
                file_type=file_type,
                text="",
                success=False,
                error=str(e)
            )

    def process_bytes(self, data: bytes, filename: str) -> ProcessedFile:
        """
        Process file from bytes (for web uploads).

        Args:
            data: File content as bytes
            filename: Original filename (for extension detection)

        Returns:
            ProcessedFile with extracted text
        """
        ext = Path(filename).suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            return ProcessedFile(
                filename=filename,
                file_type="unknown",
                text="",
                success=False,
                error=f"Unsupported file type: {ext}"
            )

        file_type = self.SUPPORTED_EXTENSIONS[ext]

        try:
            if file_type == 'pdf':
                text, page_count = self._process_pdf_bytes(data)
            elif file_type == 'image':
                text, page_count = self._process_image_bytes(data)
            elif file_type == 'text':
                text = data.decode('utf-8', errors='ignore')
                page_count = 1
            else:
                raise ValueError(f"Unknown file type: {file_type}")

            return ProcessedFile(
                filename=filename,
                file_type=file_type,
                text=text,
                page_count=page_count,
                success=True
            )

        except Exception as e:
            return ProcessedFile(
                filename=filename,
                file_type=file_type,
                text="",
                success=False,
                error=str(e)
            )

    def _process_pdf(self, file_path: str) -> Tuple[str, int]:
        """Extract text from PDF file."""
        text_parts = []
        page_count = 0

        # Try pdfplumber first (better table extraction)
        if self.has_pdfplumber:
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                page_count = len(pdf.pages)
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)

                    # Also try to extract tables
                    tables = page.extract_tables()
                    for table in tables:
                        for row in table:
                            if row:
                                row_text = ' | '.join(str(cell) if cell else '' for cell in row)
                                if row_text.strip():
                                    text_parts.append(row_text)

        # Fallback to PyPDF2
        elif self.has_pypdf:
            from PyPDF2 import PdfReader
            with open(file_path, 'rb') as f:
                reader = PdfReader(f)
                page_count = len(reader.pages)
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)

        else:
            raise ImportError("No PDF library available. Install pdfplumber or PyPDF2.")

        text = '\n'.join(text_parts)

        # If no text extracted, try OCR
        if not text.strip() and self.use_ocr and self.has_pdf2image and self.has_pytesseract:
            text, page_count = self._ocr_pdf(file_path)

        return text, page_count

    def _process_pdf_bytes(self, data: bytes) -> Tuple[str, int]:
        """Extract text from PDF bytes."""
        text_parts = []
        page_count = 0

        if self.has_pdfplumber:
            import pdfplumber
            with pdfplumber.open(io.BytesIO(data)) as pdf:
                page_count = len(pdf.pages)
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)

        elif self.has_pypdf:
            from PyPDF2 import PdfReader
            reader = PdfReader(io.BytesIO(data))
            page_count = len(reader.pages)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)

        else:
            raise ImportError("No PDF library available.")

        return '\n'.join(text_parts), page_count

    def _process_image(self, file_path: str) -> Tuple[str, int]:
        """Extract text from image using OCR."""
        if not self.has_pytesseract or not self.has_pillow:
            raise ImportError("OCR requires pytesseract and Pillow. Install with: pip install pytesseract Pillow")

        import pytesseract
        from PIL import Image

        image = Image.open(file_path)
        text = pytesseract.image_to_string(image)

        return text, 1

    def _process_image_bytes(self, data: bytes) -> Tuple[str, int]:
        """Extract text from image bytes using OCR."""
        if not self.has_pytesseract or not self.has_pillow:
            raise ImportError("OCR requires pytesseract and Pillow.")

        import pytesseract
        from PIL import Image

        image = Image.open(io.BytesIO(data))
        text = pytesseract.image_to_string(image)

        return text, 1

    def _process_text(self, file_path: str) -> Tuple[str, int]:
        """Read text file."""
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            text = f.read()
        return text, 1

    def _ocr_pdf(self, file_path: str) -> Tuple[str, int]:
        """OCR a scanned PDF."""
        import pdf2image
        import pytesseract

        images = pdf2image.convert_from_path(file_path)
        text_parts = []

        for image in images:
            text = pytesseract.image_to_string(image)
            text_parts.append(text)

        return '\n'.join(text_parts), len(images)

    def process_batch(self, file_paths: List[str]) -> List[ProcessedFile]:
        """
        Process multiple files.

        Args:
            file_paths: List of file paths

        Returns:
            List of ProcessedFile results
        """
        return [self.process_file(path) for path in file_paths]


# =============================================================================
# BATCH PROCESSING
# =============================================================================

class BatchProcessor:
    """
    Process multiple invoices in batch.
    """

    def __init__(self, file_processor: FileProcessor = None):
        self.file_processor = file_processor or FileProcessor()

    def process_folder(self, folder_path: str,
                      recursive: bool = False) -> List[ProcessedFile]:
        """
        Process all supported files in a folder.

        Args:
            folder_path: Path to folder
            recursive: Whether to process subfolders

        Returns:
            List of ProcessedFile results
        """
        folder = Path(folder_path)
        if not folder.is_dir():
            raise ValueError(f"Not a directory: {folder_path}")

        files = []
        pattern = '**/*' if recursive else '*'

        for ext in FileProcessor.SUPPORTED_EXTENSIONS:
            files.extend(folder.glob(f'{pattern}{ext}'))

        return [self.file_processor.process_file(str(f)) for f in files]


# =============================================================================
# USAGE EXAMPLE
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  File Processor - Dependency Check")
    print("=" * 60)

    processor = FileProcessor()

    print("\nAvailable libraries:")
    print(f"  PyPDF2: {'✓' if processor.has_pypdf else '✗'}")
    print(f"  pdfplumber: {'✓' if processor.has_pdfplumber else '✗'}")
    print(f"  pytesseract (OCR): {'✓' if processor.has_pytesseract else '✗'}")
    print(f"  Pillow (images): {'✓' if processor.has_pillow else '✗'}")
    print(f"  pdf2image: {'✓' if processor.has_pdf2image else '✗'}")

    print("\nSupported file types:")
    for ext, ftype in FileProcessor.SUPPORTED_EXTENSIONS.items():
        print(f"  {ext}: {ftype}")

    print("\nTo install all dependencies:")
    print("  pip install PyPDF2 pdfplumber pytesseract Pillow pdf2image")
    print("\nNote: pytesseract also requires Tesseract OCR installed on your system.")
