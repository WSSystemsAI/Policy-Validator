"""CSV file handler with intelligent processing capabilities."""

from typing import Any, Dict, List, Optional, Union, Iterator, Callable
from pathlib import Path
import pandas as pd
import csv
import chardet
import logging
import os
from io import StringIO

from .base_handler import BaseHandler, SheetMetadata, SpreadsheetData

logger = logging.getLogger(__name__)


class CSVHandler(BaseHandler):
    """Handler for CSV files with advanced processing features."""

    # Common delimiters to try
    COMMON_DELIMITERS = [",", ";", "\t", "|", ":", " "]

    # Common encodings to try
    COMMON_ENCODINGS = ["utf-8", "utf-8-sig", "latin-1", "cp1252", "iso-8859-1"]

    def __init__(self, file_path: Optional[Union[str, Path]] = None):
        """
        Initialize CSV handler.

        Args:
            file_path: Path to CSV file.
        """
        super().__init__(file_path)
        self._detected_delimiter: Optional[str] = None
        self._detected_encoding: Optional[str] = None
        self._chunk_size: int = 100000  # Rows per chunk for large files
        self._large_file_threshold: int = 100 * 1024 * 1024  # 100MB

    def get_supported_extensions(self) -> List[str]:
        """Get supported CSV extensions."""
        return [".csv", ".tsv", ".txt"]

    def detect_encoding(self, sample_size: int = 100000) -> str:
        """
        Detect file encoding using chardet.

        Args:
            sample_size: Number of bytes to sample.

        Returns:
            Detected encoding string.
        """
        if not self.validate_file():
            return "utf-8"

        try:
            with open(self.file_path, "rb") as f:
                raw_data = f.read(sample_size)
                result = chardet.detect(raw_data)
                encoding = result.get("encoding", "utf-8")
                confidence = result.get("confidence", 0)

                logger.info(f"Detected encoding: {encoding} (confidence: {confidence:.2%})")

                # Map some common aliases
                encoding_map = {
                    "ascii": "utf-8",
                    "ISO-8859-1": "latin-1",
                    "Windows-1252": "cp1252",
                }
                self._detected_encoding = encoding_map.get(encoding, encoding)
                return self._detected_encoding

        except Exception as e:
            logger.warning(f"Encoding detection failed: {e}, defaulting to utf-8")
            self._detected_encoding = "utf-8"
            return self._detected_encoding

    def detect_delimiter(self, sample_lines: int = 20) -> str:
        """
        Detect the delimiter used in the CSV file.

        Args:
            sample_lines: Number of lines to sample for detection.

        Returns:
            Detected delimiter character.
        """
        if not self.validate_file():
            return ","

        encoding = self._detected_encoding or self.detect_encoding()

        try:
            with open(self.file_path, "r", encoding=encoding, errors="replace") as f:
                sample = "".join(f.readline() for _ in range(sample_lines))

            # Use csv.Sniffer first
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters="".join(self.COMMON_DELIMITERS))
                self._detected_delimiter = dialect.delimiter
                logger.info(f"Detected delimiter via Sniffer: '{self._detected_delimiter}'")
                return self._detected_delimiter
            except csv.Error:
                pass

            # Fallback: count delimiter occurrences
            delimiter_counts = {}
            for delimiter in self.COMMON_DELIMITERS:
                count = sample.count(delimiter)
                if count > 0:
                    delimiter_counts[delimiter] = count

            if delimiter_counts:
                # Choose delimiter with highest consistent count per line
                best_delimiter = max(delimiter_counts, key=delimiter_counts.get)
                self._detected_delimiter = best_delimiter
                logger.info(f"Detected delimiter via counting: '{self._detected_delimiter}'")
                return self._detected_delimiter

            self._detected_delimiter = ","
            return self._detected_delimiter

        except Exception as e:
            logger.warning(f"Delimiter detection failed: {e}, defaulting to comma")
            self._detected_delimiter = ","
            return self._detected_delimiter

    def is_large_file(self) -> bool:
        """Check if file exceeds large file threshold."""
        if not self.validate_file():
            return False
        return os.path.getsize(self.file_path) > self._large_file_threshold

    def read(
        self,
        encoding: Optional[str] = None,
        delimiter: Optional[str] = None,
        chunk_size: Optional[int] = None,
        dtype_inference: bool = True,
        **kwargs
    ) -> Dict[str, SpreadsheetData]:
        """
        Read CSV file with intelligent detection.

        Args:
            encoding: File encoding (auto-detected if None).
            delimiter: Delimiter character (auto-detected if None).
            chunk_size: Rows per chunk for streaming (auto for large files).
            dtype_inference: Whether to infer data types.
            **kwargs: Additional pandas read_csv arguments.

        Returns:
            Dictionary with single sheet data.
        """
        if not self.validate_file():
            raise FileNotFoundError(f"File not found: {self.file_path}")

        # Auto-detect encoding and delimiter
        if encoding is None:
            encoding = self.detect_encoding()
        if delimiter is None:
            delimiter = self.detect_delimiter()

        self._data = {}

        try:
            # Handle large files with streaming
            if self.is_large_file():
                logger.info(f"Large file detected, using streaming mode")
                df = self._read_large_file(
                    encoding=encoding,
                    delimiter=delimiter,
                    chunk_size=chunk_size or self._chunk_size,
                    **kwargs
                )
            else:
                df = pd.read_csv(
                    self.file_path,
                    encoding=encoding,
                    delimiter=delimiter,
                    **kwargs
                )

            # Infer data types
            if dtype_inference:
                df = self._infer_dtypes(df)

            sheet_name = Path(self.file_path).stem
            metadata = SheetMetadata(
                name=sheet_name,
                row_count=len(df),
                column_count=len(df.columns),
                has_headers=True,
                formatting={"encoding": encoding, "delimiter": delimiter}
            )

            self._data[sheet_name] = SpreadsheetData(
                dataframe=df,
                metadata=metadata,
                source_path=str(self.file_path),
                sheet_name=sheet_name
            )

            logger.info(f"Successfully read CSV: {len(df)} rows, {len(df.columns)} columns")
            return self._data

        except Exception as e:
            logger.error(f"Error reading CSV file: {e}")
            raise

    def _read_large_file(
        self,
        encoding: str,
        delimiter: str,
        chunk_size: int,
        **kwargs
    ) -> pd.DataFrame:
        """
        Read large CSV file in chunks.

        Args:
            encoding: File encoding.
            delimiter: Delimiter character.
            chunk_size: Rows per chunk.
            **kwargs: Additional read_csv arguments.

        Returns:
            Combined DataFrame.
        """
        chunks = []

        reader = pd.read_csv(
            self.file_path,
            encoding=encoding,
            delimiter=delimiter,
            chunksize=chunk_size,
            low_memory=False,
            **kwargs
        )

        for i, chunk in enumerate(reader):
            chunks.append(chunk)
            logger.debug(f"Read chunk {i + 1}: {len(chunk)} rows")

        return pd.concat(chunks, ignore_index=True)

    def stream_read(
        self,
        chunk_size: Optional[int] = None,
        process_func: Optional[Callable[[pd.DataFrame], pd.DataFrame]] = None,
        **kwargs
    ) -> Iterator[pd.DataFrame]:
        """
        Stream read CSV file for memory-efficient processing.

        Args:
            chunk_size: Rows per chunk.
            process_func: Optional function to process each chunk.
            **kwargs: Additional read_csv arguments.

        Yields:
            DataFrame chunks.
        """
        if not self.validate_file():
            raise FileNotFoundError(f"File not found: {self.file_path}")

        encoding = self._detected_encoding or self.detect_encoding()
        delimiter = self._detected_delimiter or self.detect_delimiter()
        chunk_size = chunk_size or self._chunk_size

        reader = pd.read_csv(
            self.file_path,
            encoding=encoding,
            delimiter=delimiter,
            chunksize=chunk_size,
            **kwargs
        )

        for chunk in reader:
            if process_func:
                chunk = process_func(chunk)
            yield chunk

    def _infer_dtypes(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Intelligently infer and convert data types.

        Args:
            df: Input DataFrame.

        Returns:
            DataFrame with inferred types.
        """
        for col in df.columns:
            # Skip if already properly typed
            if df[col].dtype != object:
                continue

            # Try numeric conversion
            try:
                numeric = pd.to_numeric(df[col], errors="coerce")
                if numeric.notna().sum() / len(df) > 0.9:  # 90% success rate
                    df[col] = numeric
                    continue
            except Exception:
                pass

            # Try datetime conversion
            try:
                datetime = pd.to_datetime(df[col], errors="coerce", infer_datetime_format=True)
                if datetime.notna().sum() / len(df) > 0.9:
                    df[col] = datetime
                    continue
            except Exception:
                pass

            # Try boolean conversion
            bool_map = {"true": True, "false": False, "yes": True, "no": False, "1": True, "0": False}
            lower_col = df[col].astype(str).str.lower()
            if lower_col.isin(bool_map.keys()).all():
                df[col] = lower_col.map(bool_map)

        return df

    def write(
        self,
        data: Dict[str, SpreadsheetData],
        destination: Union[str, Path],
        encoding: str = "utf-8",
        delimiter: str = ",",
        include_index: bool = False,
        **kwargs
    ) -> bool:
        """
        Write data to CSV file.

        Args:
            data: Dictionary with sheet data.
            destination: Output file path.
            encoding: Output encoding.
            delimiter: Output delimiter.
            include_index: Whether to include index column.
            **kwargs: Additional to_csv arguments.

        Returns:
            True if successful.
        """
        destination = Path(destination)

        try:
            # CSV only supports single sheet, use first one
            sheet_data = list(data.values())[0]
            df = sheet_data.dataframe

            df.to_csv(
                destination,
                encoding=encoding,
                sep=delimiter,
                index=include_index,
                **kwargs
            )

            logger.info(f"Successfully wrote CSV to {destination}")
            return True

        except Exception as e:
            logger.error(f"Error writing CSV file: {e}")
            raise

    def write_chunked(
        self,
        data_iterator: Iterator[pd.DataFrame],
        destination: Union[str, Path],
        encoding: str = "utf-8",
        delimiter: str = ",",
        **kwargs
    ) -> bool:
        """
        Write large data in chunks.

        Args:
            data_iterator: Iterator of DataFrames to write.
            destination: Output file path.
            encoding: Output encoding.
            delimiter: Output delimiter.
            **kwargs: Additional to_csv arguments.

        Returns:
            True if successful.
        """
        destination = Path(destination)
        header_written = False

        try:
            for chunk in data_iterator:
                chunk.to_csv(
                    destination,
                    mode="a",
                    encoding=encoding,
                    sep=delimiter,
                    index=False,
                    header=not header_written,
                    **kwargs
                )
                header_written = True

            logger.info(f"Successfully wrote chunked CSV to {destination}")
            return True

        except Exception as e:
            logger.error(f"Error writing chunked CSV: {e}")
            raise

    def get_sheet_names(self) -> List[str]:
        """Get sheet names (CSV has only one 'sheet')."""
        if self.file_path:
            return [Path(self.file_path).stem]
        return []

    def validate_csv_structure(self) -> Dict[str, Any]:
        """
        Validate CSV structure and return diagnostic info.

        Returns:
            Dictionary with validation results.
        """
        if not self.validate_file():
            return {"valid": False, "error": "File not found"}

        encoding = self.detect_encoding()
        delimiter = self.detect_delimiter()

        try:
            with open(self.file_path, "r", encoding=encoding, errors="replace") as f:
                lines = [f.readline() for _ in range(100)]

            field_counts = [len(line.split(delimiter)) for line in lines if line.strip()]

            return {
                "valid": True,
                "encoding": encoding,
                "delimiter": delimiter,
                "sample_rows": len(field_counts),
                "field_counts": {
                    "min": min(field_counts) if field_counts else 0,
                    "max": max(field_counts) if field_counts else 0,
                    "consistent": len(set(field_counts)) == 1,
                },
                "file_size_mb": os.path.getsize(self.file_path) / (1024 * 1024),
            }

        except Exception as e:
            return {"valid": False, "error": str(e)}

    def convert_to_excel(self, destination: Union[str, Path], **kwargs) -> bool:
        """
        Convert CSV to Excel format.

        Args:
            destination: Output Excel file path.
            **kwargs: Additional options.

        Returns:
            True if successful.
        """
        from .excel_handler import ExcelHandler

        if not self._data:
            self.read()

        excel_handler = ExcelHandler()
        return excel_handler.write(self._data, destination, **kwargs)
