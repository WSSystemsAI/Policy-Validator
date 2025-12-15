"""Google Sheets handler for real-time cloud spreadsheet operations."""

from typing import Any, Dict, List, Optional, Union
from pathlib import Path
import pandas as pd
import logging
import json
import os

from .base_handler import BaseHandler, SheetMetadata, SpreadsheetData

logger = logging.getLogger(__name__)

# Conditional imports for Google Sheets
try:
    import gspread
    from google.oauth2.service_account import Credentials
    from google.oauth2.credentials import Credentials as UserCredentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    GSPREAD_AVAILABLE = True
except ImportError:
    GSPREAD_AVAILABLE = False
    logger.warning("Google Sheets dependencies not installed. Run: pip install gspread google-auth google-auth-oauthlib")


class GoogleSheetsHandler(BaseHandler):
    """Handler for Google Sheets with real-time editing capabilities."""

    SCOPES = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive.file",
    ]

    def __init__(
        self,
        spreadsheet_id: Optional[str] = None,
        credentials_path: Optional[Union[str, Path]] = None,
        token_path: Optional[Union[str, Path]] = None,
    ):
        """
        Initialize Google Sheets handler.

        Args:
            spreadsheet_id: Google Sheets spreadsheet ID.
            credentials_path: Path to credentials JSON file.
            token_path: Path to save/load user token.
        """
        super().__init__(None)

        if not GSPREAD_AVAILABLE:
            raise ImportError(
                "Google Sheets dependencies not installed. "
                "Run: pip install gspread google-auth google-auth-oauthlib"
            )

        self.spreadsheet_id = spreadsheet_id
        self.credentials_path = Path(credentials_path) if credentials_path else None
        self.token_path = Path(token_path) if token_path else Path("token.json")

        self._client: Optional[gspread.Client] = None
        self._spreadsheet: Optional[gspread.Spreadsheet] = None

    def authenticate_service_account(self, credentials_path: Optional[Union[str, Path]] = None) -> bool:
        """
        Authenticate using a service account.

        Args:
            credentials_path: Path to service account JSON file.

        Returns:
            True if authentication successful.
        """
        creds_path = Path(credentials_path) if credentials_path else self.credentials_path

        if not creds_path or not creds_path.exists():
            raise FileNotFoundError(f"Credentials file not found: {creds_path}")

        try:
            creds = Credentials.from_service_account_file(
                str(creds_path),
                scopes=self.SCOPES
            )
            self._client = gspread.authorize(creds)
            logger.info("Successfully authenticated with service account")
            return True

        except Exception as e:
            logger.error(f"Service account authentication failed: {e}")
            raise

    def authenticate_oauth(
        self,
        credentials_path: Optional[Union[str, Path]] = None,
        token_path: Optional[Union[str, Path]] = None,
    ) -> bool:
        """
        Authenticate using OAuth2 (user credentials).

        Args:
            credentials_path: Path to OAuth client credentials JSON.
            token_path: Path to save/load token.

        Returns:
            True if authentication successful.
        """
        creds_path = Path(credentials_path) if credentials_path else self.credentials_path
        tok_path = Path(token_path) if token_path else self.token_path

        creds = None

        # Load existing token
        if tok_path.exists():
            try:
                with open(tok_path, "r") as f:
                    token_data = json.load(f)
                creds = UserCredentials.from_authorized_user_info(token_data, self.SCOPES)
            except Exception as e:
                logger.warning(f"Could not load existing token: {e}")

        # Refresh or get new credentials
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not creds_path or not creds_path.exists():
                    raise FileNotFoundError(f"Credentials file not found: {creds_path}")

                flow = InstalledAppFlow.from_client_secrets_file(
                    str(creds_path),
                    self.SCOPES
                )
                creds = flow.run_local_server(port=0)

            # Save token for future use
            with open(tok_path, "w") as f:
                f.write(creds.to_json())

        self._client = gspread.authorize(creds)
        logger.info("Successfully authenticated with OAuth")
        return True

    def open_spreadsheet(
        self,
        spreadsheet_id: Optional[str] = None,
        spreadsheet_name: Optional[str] = None,
        spreadsheet_url: Optional[str] = None,
    ) -> bool:
        """
        Open a Google Spreadsheet.

        Args:
            spreadsheet_id: Spreadsheet ID.
            spreadsheet_name: Spreadsheet name.
            spreadsheet_url: Full spreadsheet URL.

        Returns:
            True if successful.
        """
        if not self._client:
            raise RuntimeError("Not authenticated. Call authenticate_* first.")

        try:
            if spreadsheet_id or self.spreadsheet_id:
                self._spreadsheet = self._client.open_by_key(
                    spreadsheet_id or self.spreadsheet_id
                )
            elif spreadsheet_url:
                self._spreadsheet = self._client.open_by_url(spreadsheet_url)
            elif spreadsheet_name:
                self._spreadsheet = self._client.open(spreadsheet_name)
            else:
                raise ValueError("Must provide spreadsheet_id, spreadsheet_name, or spreadsheet_url")

            self.spreadsheet_id = self._spreadsheet.id
            logger.info(f"Opened spreadsheet: {self._spreadsheet.title}")
            return True

        except Exception as e:
            logger.error(f"Error opening spreadsheet: {e}")
            raise

    def read(
        self,
        sheet_names: Optional[List[str]] = None,
        **kwargs
    ) -> Dict[str, SpreadsheetData]:
        """
        Read data from Google Sheets.

        Args:
            sheet_names: Specific sheets to read (None for all).
            **kwargs: Additional options.

        Returns:
            Dictionary mapping sheet names to SpreadsheetData.
        """
        if not self._spreadsheet:
            raise RuntimeError("No spreadsheet opened. Call open_spreadsheet first.")

        self._data = {}

        try:
            worksheets = self._spreadsheet.worksheets()
            sheets_to_read = sheet_names if sheet_names else [ws.title for ws in worksheets]

            for sheet_name in sheets_to_read:
                try:
                    worksheet = self._spreadsheet.worksheet(sheet_name)
                    records = worksheet.get_all_records()

                    if records:
                        df = pd.DataFrame(records)
                    else:
                        # Get all values if no records (empty or header-only)
                        values = worksheet.get_all_values()
                        if values and len(values) > 0:
                            df = pd.DataFrame(values[1:], columns=values[0]) if len(values) > 1 else pd.DataFrame(columns=values[0])
                        else:
                            df = pd.DataFrame()

                    # Get merged cells
                    merged_cells = []
                    try:
                        for merge in worksheet.merges:
                            merged_cells.append(merge)
                    except Exception:
                        pass

                    metadata = SheetMetadata(
                        name=sheet_name,
                        row_count=len(df),
                        column_count=len(df.columns),
                        has_headers=True,
                        merged_cells=merged_cells,
                    )

                    self._data[sheet_name] = SpreadsheetData(
                        dataframe=df,
                        metadata=metadata,
                        source_path=f"google_sheets://{self.spreadsheet_id}",
                        sheet_name=sheet_name,
                    )

                except gspread.exceptions.WorksheetNotFound:
                    logger.warning(f"Worksheet '{sheet_name}' not found")

            logger.info(f"Read {len(self._data)} sheets from Google Sheets")
            return self._data

        except Exception as e:
            logger.error(f"Error reading Google Sheets: {e}")
            raise

    def write(
        self,
        data: Dict[str, SpreadsheetData],
        destination: Optional[Union[str, Path]] = None,
        create_new: bool = False,
        clear_existing: bool = True,
        **kwargs
    ) -> bool:
        """
        Write data to Google Sheets.

        Args:
            data: Dictionary mapping sheet names to SpreadsheetData.
            destination: Spreadsheet name for new spreadsheet (if create_new=True).
            create_new: Whether to create a new spreadsheet.
            clear_existing: Whether to clear existing data before writing.
            **kwargs: Additional options.

        Returns:
            True if successful.
        """
        try:
            if create_new:
                if not destination:
                    raise ValueError("Must provide destination name for new spreadsheet")
                self._spreadsheet = self._client.create(str(destination))
                self.spreadsheet_id = self._spreadsheet.id
                logger.info(f"Created new spreadsheet: {destination}")

            if not self._spreadsheet:
                raise RuntimeError("No spreadsheet opened. Call open_spreadsheet first.")

            for sheet_name, sheet_data in data.items():
                df = sheet_data.dataframe

                # Get or create worksheet
                try:
                    worksheet = self._spreadsheet.worksheet(sheet_name)
                    if clear_existing:
                        worksheet.clear()
                except gspread.exceptions.WorksheetNotFound:
                    worksheet = self._spreadsheet.add_worksheet(
                        title=sheet_name,
                        rows=len(df) + 1,
                        cols=len(df.columns)
                    )

                # Prepare data for update
                values = [df.columns.tolist()] + df.values.tolist()

                # Convert values to strings and handle NaN
                clean_values = []
                for row in values:
                    clean_row = []
                    for val in row:
                        if pd.isna(val):
                            clean_row.append("")
                        else:
                            clean_row.append(str(val))
                    clean_values.append(clean_row)

                # Update worksheet
                worksheet.update(clean_values, value_input_option="USER_ENTERED")
                logger.info(f"Updated sheet '{sheet_name}' with {len(df)} rows")

            return True

        except Exception as e:
            logger.error(f"Error writing to Google Sheets: {e}")
            raise

    def get_sheet_names(self) -> List[str]:
        """Get list of worksheet names."""
        if not self._spreadsheet:
            return []
        return [ws.title for ws in self._spreadsheet.worksheets()]

    def update_cell(self, sheet_name: str, cell: str, value: Any) -> bool:
        """
        Update a single cell.

        Args:
            sheet_name: Worksheet name.
            cell: Cell reference (e.g., 'A1').
            value: Value to set.

        Returns:
            True if successful.
        """
        if not self._spreadsheet:
            raise RuntimeError("No spreadsheet opened")

        try:
            worksheet = self._spreadsheet.worksheet(sheet_name)
            worksheet.update_acell(cell, value)
            logger.debug(f"Updated cell {cell} in {sheet_name}")
            return True
        except Exception as e:
            logger.error(f"Error updating cell: {e}")
            raise

    def update_range(
        self,
        sheet_name: str,
        range_notation: str,
        values: List[List[Any]]
    ) -> bool:
        """
        Update a range of cells.

        Args:
            sheet_name: Worksheet name.
            range_notation: Range notation (e.g., 'A1:C10').
            values: 2D list of values.

        Returns:
            True if successful.
        """
        if not self._spreadsheet:
            raise RuntimeError("No spreadsheet opened")

        try:
            worksheet = self._spreadsheet.worksheet(sheet_name)
            worksheet.update(range_notation, values)
            logger.debug(f"Updated range {range_notation} in {sheet_name}")
            return True
        except Exception as e:
            logger.error(f"Error updating range: {e}")
            raise

    def append_rows(
        self,
        sheet_name: str,
        rows: List[List[Any]]
    ) -> bool:
        """
        Append rows to the end of a worksheet.

        Args:
            sheet_name: Worksheet name.
            rows: List of rows to append.

        Returns:
            True if successful.
        """
        if not self._spreadsheet:
            raise RuntimeError("No spreadsheet opened")

        try:
            worksheet = self._spreadsheet.worksheet(sheet_name)
            worksheet.append_rows(rows)
            logger.info(f"Appended {len(rows)} rows to {sheet_name}")
            return True
        except Exception as e:
            logger.error(f"Error appending rows: {e}")
            raise

    def create_worksheet(
        self,
        title: str,
        rows: int = 1000,
        cols: int = 26
    ) -> bool:
        """
        Create a new worksheet.

        Args:
            title: Worksheet title.
            rows: Number of rows.
            cols: Number of columns.

        Returns:
            True if successful.
        """
        if not self._spreadsheet:
            raise RuntimeError("No spreadsheet opened")

        try:
            self._spreadsheet.add_worksheet(title=title, rows=rows, cols=cols)
            logger.info(f"Created worksheet: {title}")
            return True
        except Exception as e:
            logger.error(f"Error creating worksheet: {e}")
            raise

    def delete_worksheet(self, title: str) -> bool:
        """
        Delete a worksheet.

        Args:
            title: Worksheet title.

        Returns:
            True if successful.
        """
        if not self._spreadsheet:
            raise RuntimeError("No spreadsheet opened")

        try:
            worksheet = self._spreadsheet.worksheet(title)
            self._spreadsheet.del_worksheet(worksheet)
            logger.info(f"Deleted worksheet: {title}")
            return True
        except Exception as e:
            logger.error(f"Error deleting worksheet: {e}")
            raise

    def share(
        self,
        email: str,
        role: str = "reader",
        notify: bool = True
    ) -> bool:
        """
        Share spreadsheet with a user.

        Args:
            email: User's email address.
            role: Permission role ('reader', 'writer', 'owner').
            notify: Whether to send notification email.

        Returns:
            True if successful.
        """
        if not self._spreadsheet:
            raise RuntimeError("No spreadsheet opened")

        try:
            self._spreadsheet.share(email, perm_type="user", role=role, notify=notify)
            logger.info(f"Shared spreadsheet with {email} as {role}")
            return True
        except Exception as e:
            logger.error(f"Error sharing spreadsheet: {e}")
            raise

    def get_spreadsheet_url(self) -> str:
        """Get the URL of the current spreadsheet."""
        if not self._spreadsheet:
            return ""
        return self._spreadsheet.url

    def export_to_excel(self, destination: Union[str, Path]) -> bool:
        """
        Export Google Sheets to Excel file.

        Args:
            destination: Output Excel file path.

        Returns:
            True if successful.
        """
        from .excel_handler import ExcelHandler

        if not self._data:
            self.read()

        excel_handler = ExcelHandler()
        return excel_handler.write(self._data, destination)

    def export_to_csv(self, destination: Union[str, Path], sheet_name: Optional[str] = None) -> bool:
        """
        Export a worksheet to CSV.

        Args:
            destination: Output CSV file path.
            sheet_name: Worksheet to export (first if None).

        Returns:
            True if successful.
        """
        from .csv_handler import CSVHandler

        if not self._data:
            self.read()

        if sheet_name is None and self._data:
            sheet_name = list(self._data.keys())[0]

        if sheet_name and sheet_name in self._data:
            csv_handler = CSVHandler()
            return csv_handler.write({sheet_name: self._data[sheet_name]}, destination)

        return False
