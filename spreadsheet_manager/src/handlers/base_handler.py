"""Base handler class for all file format handlers."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Union
from pathlib import Path
import pandas as pd
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class SheetMetadata:
    """Metadata about a sheet/worksheet."""
    name: str
    row_count: int
    column_count: int
    has_headers: bool = True
    merged_cells: List[str] = field(default_factory=list)
    formatting: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SpreadsheetData:
    """Container for spreadsheet data with metadata."""
    dataframe: pd.DataFrame
    metadata: SheetMetadata
    source_path: Optional[str] = None
    sheet_name: Optional[str] = None

    def __post_init__(self):
        if self.metadata.row_count == 0:
            self.metadata.row_count = len(self.dataframe)
        if self.metadata.column_count == 0:
            self.metadata.column_count = len(self.dataframe.columns)


class BaseHandler(ABC):
    """Abstract base class for file format handlers."""

    def __init__(self, file_path: Optional[Union[str, Path]] = None):
        """
        Initialize the handler.

        Args:
            file_path: Optional path to the file to handle.
        """
        self.file_path = Path(file_path) if file_path else None
        self._data: Dict[str, SpreadsheetData] = {}
        self._formatting_cache: Dict[str, Any] = {}
        self.logger = logging.getLogger(self.__class__.__name__)

    @abstractmethod
    def read(self, **kwargs) -> Dict[str, SpreadsheetData]:
        """
        Read data from the source.

        Returns:
            Dictionary mapping sheet names to SpreadsheetData objects.
        """
        pass

    @abstractmethod
    def write(self, data: Dict[str, SpreadsheetData], destination: Union[str, Path], **kwargs) -> bool:
        """
        Write data to destination.

        Args:
            data: Dictionary mapping sheet names to SpreadsheetData objects.
            destination: Path to write to.

        Returns:
            True if successful, False otherwise.
        """
        pass

    @abstractmethod
    def get_sheet_names(self) -> List[str]:
        """
        Get list of sheet names.

        Returns:
            List of sheet names in the file.
        """
        pass

    def validate_file(self) -> bool:
        """
        Validate that the file exists and is readable.

        Returns:
            True if file is valid, False otherwise.
        """
        if self.file_path is None:
            return False
        return self.file_path.exists() and self.file_path.is_file()

    def get_supported_extensions(self) -> List[str]:
        """
        Get list of supported file extensions.

        Returns:
            List of supported extensions (e.g., ['.xlsx', '.xls']).
        """
        return []

    def preview(self, rows: int = 10, sheet_name: Optional[str] = None) -> pd.DataFrame:
        """
        Get a preview of the data.

        Args:
            rows: Number of rows to preview.
            sheet_name: Name of sheet to preview (uses first sheet if None).

        Returns:
            DataFrame with preview data.
        """
        if not self._data:
            self.read()

        if sheet_name is None:
            sheet_name = list(self._data.keys())[0] if self._data else None

        if sheet_name and sheet_name in self._data:
            return self._data[sheet_name].dataframe.head(rows)

        return pd.DataFrame()

    def get_data(self, sheet_name: Optional[str] = None) -> Optional[SpreadsheetData]:
        """
        Get data for a specific sheet.

        Args:
            sheet_name: Name of sheet (uses first sheet if None).

        Returns:
            SpreadsheetData object or None.
        """
        if not self._data:
            self.read()

        if sheet_name is None and self._data:
            sheet_name = list(self._data.keys())[0]

        return self._data.get(sheet_name) if sheet_name else None

    def set_data(self, sheet_name: str, data: SpreadsheetData) -> None:
        """
        Set data for a specific sheet.

        Args:
            sheet_name: Name of the sheet.
            data: SpreadsheetData object to set.
        """
        self._data[sheet_name] = data

    @property
    def all_data(self) -> Dict[str, SpreadsheetData]:
        """Get all loaded data."""
        return self._data
