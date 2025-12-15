"""Excel file handler with full formatting support."""

from typing import Any, Dict, List, Optional, Union
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, Fill, Border, Alignment, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.utils import get_column_letter
from openpyxl.cell.cell import MergedCell
import logging

from .base_handler import BaseHandler, SheetMetadata, SpreadsheetData

logger = logging.getLogger(__name__)


class ExcelHandler(BaseHandler):
    """Handler for Excel files (.xlsx, .xls)."""

    def __init__(self, file_path: Optional[Union[str, Path]] = None):
        """
        Initialize Excel handler.

        Args:
            file_path: Path to Excel file.
        """
        super().__init__(file_path)
        self._workbook: Optional[Workbook] = None
        self._cell_styles: Dict[str, Dict[str, Any]] = {}

    def get_supported_extensions(self) -> List[str]:
        """Get supported Excel extensions."""
        return [".xlsx", ".xls", ".xlsm"]

    def read(
        self,
        sheet_names: Optional[List[str]] = None,
        preserve_formatting: bool = True,
        **kwargs
    ) -> Dict[str, SpreadsheetData]:
        """
        Read Excel file with optional formatting preservation.

        Args:
            sheet_names: Specific sheets to read (None for all).
            preserve_formatting: Whether to preserve cell formatting.
            **kwargs: Additional arguments for pandas read_excel.

        Returns:
            Dictionary mapping sheet names to SpreadsheetData objects.
        """
        if not self.validate_file():
            raise FileNotFoundError(f"File not found: {self.file_path}")

        self._data = {}

        try:
            # Load workbook for formatting info
            if preserve_formatting:
                self._workbook = load_workbook(
                    self.file_path,
                    data_only=False,
                    keep_vba=True if str(self.file_path).endswith('.xlsm') else False
                )
                self._extract_formatting()

            # Read data with pandas
            excel_file = pd.ExcelFile(self.file_path)
            available_sheets = excel_file.sheet_names

            sheets_to_read = sheet_names if sheet_names else available_sheets

            for sheet in sheets_to_read:
                if sheet not in available_sheets:
                    logger.warning(f"Sheet '{sheet}' not found in file")
                    continue

                df = pd.read_excel(
                    excel_file,
                    sheet_name=sheet,
                    **kwargs
                )

                # Get merged cells info
                merged_cells = []
                if self._workbook and sheet in self._workbook.sheetnames:
                    ws = self._workbook[sheet]
                    merged_cells = [str(mc) for mc in ws.merged_cells.ranges]

                metadata = SheetMetadata(
                    name=sheet,
                    row_count=len(df),
                    column_count=len(df.columns),
                    has_headers=True,
                    merged_cells=merged_cells,
                    formatting=self._cell_styles.get(sheet, {})
                )

                self._data[sheet] = SpreadsheetData(
                    dataframe=df,
                    metadata=metadata,
                    source_path=str(self.file_path),
                    sheet_name=sheet
                )

            logger.info(f"Successfully read {len(self._data)} sheets from {self.file_path}")
            return self._data

        except Exception as e:
            logger.error(f"Error reading Excel file: {e}")
            raise

    def _extract_formatting(self) -> None:
        """Extract cell formatting from workbook."""
        if not self._workbook:
            return

        for sheet_name in self._workbook.sheetnames:
            ws = self._workbook[sheet_name]
            self._cell_styles[sheet_name] = {}

            for row in ws.iter_rows():
                for cell in row:
                    if isinstance(cell, MergedCell):
                        continue

                    if cell.has_style:
                        cell_ref = f"{get_column_letter(cell.column)}{cell.row}"
                        self._cell_styles[sheet_name][cell_ref] = {
                            "font": self._serialize_font(cell.font),
                            "fill": self._serialize_fill(cell.fill),
                            "border": self._serialize_border(cell.border),
                            "alignment": self._serialize_alignment(cell.alignment),
                            "number_format": cell.number_format,
                        }

    def _serialize_font(self, font: Font) -> Dict[str, Any]:
        """Serialize font object to dictionary."""
        return {
            "name": font.name,
            "size": font.size,
            "bold": font.bold,
            "italic": font.italic,
            "underline": font.underline,
            "color": font.color.rgb if font.color and font.color.rgb else None,
        }

    def _serialize_fill(self, fill: Fill) -> Dict[str, Any]:
        """Serialize fill object to dictionary."""
        if isinstance(fill, PatternFill):
            return {
                "type": "pattern",
                "pattern_type": fill.patternType,
                "fg_color": fill.fgColor.rgb if fill.fgColor and fill.fgColor.rgb else None,
                "bg_color": fill.bgColor.rgb if fill.bgColor and fill.bgColor.rgb else None,
            }
        return {"type": "none"}

    def _serialize_border(self, border: Border) -> Dict[str, Any]:
        """Serialize border object to dictionary."""
        return {
            "left": border.left.style if border.left else None,
            "right": border.right.style if border.right else None,
            "top": border.top.style if border.top else None,
            "bottom": border.bottom.style if border.bottom else None,
        }

    def _serialize_alignment(self, alignment: Alignment) -> Dict[str, Any]:
        """Serialize alignment object to dictionary."""
        return {
            "horizontal": alignment.horizontal,
            "vertical": alignment.vertical,
            "wrap_text": alignment.wrap_text,
        }

    def write(
        self,
        data: Dict[str, SpreadsheetData],
        destination: Union[str, Path],
        preserve_formatting: bool = True,
        **kwargs
    ) -> bool:
        """
        Write data to Excel file.

        Args:
            data: Dictionary mapping sheet names to SpreadsheetData.
            destination: Output file path.
            preserve_formatting: Whether to preserve formatting.
            **kwargs: Additional options.

        Returns:
            True if successful.
        """
        destination = Path(destination)

        try:
            wb = Workbook()
            # Remove default sheet
            if "Sheet" in wb.sheetnames:
                del wb["Sheet"]

            for sheet_name, sheet_data in data.items():
                ws = wb.create_sheet(title=sheet_name)
                df = sheet_data.dataframe

                # Write headers
                for col_idx, col_name in enumerate(df.columns, 1):
                    ws.cell(row=1, column=col_idx, value=col_name)

                # Write data
                for row_idx, row in enumerate(df.itertuples(index=False), 2):
                    for col_idx, value in enumerate(row, 1):
                        ws.cell(row=row_idx, column=col_idx, value=value)

                # Apply formatting if available
                if preserve_formatting and sheet_data.metadata.formatting:
                    self._apply_formatting(ws, sheet_data.metadata.formatting)

                # Handle merged cells
                for merge_range in sheet_data.metadata.merged_cells:
                    try:
                        ws.merge_cells(merge_range)
                    except Exception as e:
                        logger.warning(f"Could not merge cells {merge_range}: {e}")

                # Auto-adjust column widths
                for col_idx, col_name in enumerate(df.columns, 1):
                    max_length = max(
                        len(str(col_name)),
                        df.iloc[:, col_idx - 1].astype(str).str.len().max() if len(df) > 0 else 0
                    )
                    ws.column_dimensions[get_column_letter(col_idx)].width = min(max_length + 2, 50)

            wb.save(destination)
            logger.info(f"Successfully wrote Excel file to {destination}")
            return True

        except Exception as e:
            logger.error(f"Error writing Excel file: {e}")
            raise

    def _apply_formatting(self, ws, formatting: Dict[str, Any]) -> None:
        """Apply formatting to worksheet."""
        from openpyxl.styles import Font, PatternFill, Border, Side, Alignment

        for cell_ref, style in formatting.items():
            try:
                cell = ws[cell_ref]

                if style.get("font"):
                    font_data = style["font"]
                    cell.font = Font(
                        name=font_data.get("name"),
                        size=font_data.get("size"),
                        bold=font_data.get("bold"),
                        italic=font_data.get("italic"),
                        underline=font_data.get("underline"),
                    )

                if style.get("fill") and style["fill"].get("type") == "pattern":
                    fill_data = style["fill"]
                    if fill_data.get("fg_color"):
                        cell.fill = PatternFill(
                            patternType=fill_data.get("pattern_type", "solid"),
                            fgColor=fill_data["fg_color"],
                        )

                if style.get("alignment"):
                    align_data = style["alignment"]
                    cell.alignment = Alignment(
                        horizontal=align_data.get("horizontal"),
                        vertical=align_data.get("vertical"),
                        wrap_text=align_data.get("wrap_text"),
                    )

                if style.get("number_format"):
                    cell.number_format = style["number_format"]

            except Exception as e:
                logger.warning(f"Could not apply formatting to {cell_ref}: {e}")

    def get_sheet_names(self) -> List[str]:
        """Get list of sheet names from Excel file."""
        if not self.validate_file():
            return []

        try:
            excel_file = pd.ExcelFile(self.file_path)
            return excel_file.sheet_names
        except Exception as e:
            logger.error(f"Error getting sheet names: {e}")
            return []

    def read_cell_range(
        self,
        sheet_name: str,
        start_cell: str,
        end_cell: str
    ) -> pd.DataFrame:
        """
        Read a specific cell range.

        Args:
            sheet_name: Name of the sheet.
            start_cell: Starting cell (e.g., 'A1').
            end_cell: Ending cell (e.g., 'D10').

        Returns:
            DataFrame with the cell range data.
        """
        if not self._workbook:
            self._workbook = load_workbook(self.file_path, data_only=True)

        ws = self._workbook[sheet_name]
        data = []

        for row in ws[f"{start_cell}:{end_cell}"]:
            data.append([cell.value for cell in row])

        return pd.DataFrame(data[1:], columns=data[0]) if data else pd.DataFrame()

    def get_formulas(self, sheet_name: str) -> Dict[str, str]:
        """
        Get all formulas in a sheet.

        Args:
            sheet_name: Name of the sheet.

        Returns:
            Dictionary mapping cell references to formulas.
        """
        if not self._workbook:
            self._workbook = load_workbook(self.file_path, data_only=False)

        ws = self._workbook[sheet_name]
        formulas = {}

        for row in ws.iter_rows():
            for cell in row:
                if cell.value and isinstance(cell.value, str) and cell.value.startswith("="):
                    cell_ref = f"{get_column_letter(cell.column)}{cell.row}"
                    formulas[cell_ref] = cell.value

        return formulas

    def batch_read(
        self,
        file_paths: List[Union[str, Path]],
        **kwargs
    ) -> Dict[str, Dict[str, SpreadsheetData]]:
        """
        Read multiple Excel files.

        Args:
            file_paths: List of file paths to read.
            **kwargs: Additional read options.

        Returns:
            Dictionary mapping file paths to their sheet data.
        """
        results = {}

        for path in file_paths:
            try:
                handler = ExcelHandler(path)
                results[str(path)] = handler.read(**kwargs)
            except Exception as e:
                logger.error(f"Error reading {path}: {e}")
                results[str(path)] = {}

        return results
