"""Core data manipulation operations."""

from typing import Any, Callable, Dict, List, Optional, Union, Tuple
import pandas as pd
import numpy as np
import re
import logging
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class SortOrder(Enum):
    """Sort order enumeration."""
    ASCENDING = "asc"
    DESCENDING = "desc"


@dataclass
class FilterCondition:
    """Filter condition specification."""
    column: str
    operator: str  # eq, ne, gt, lt, ge, le, contains, startswith, endswith, regex, isnull, notnull
    value: Any = None
    case_sensitive: bool = True


class DataManipulator:
    """
    Core data manipulation engine with comprehensive operations.

    Provides find/replace, column operations, row filtering,
    sorting, and duplicate handling.
    """

    def __init__(self, df: Optional[pd.DataFrame] = None):
        """
        Initialize manipulator with optional DataFrame.

        Args:
            df: DataFrame to manipulate.
        """
        self._df = df.copy() if df is not None else pd.DataFrame()
        self._original_df = df.copy() if df is not None else pd.DataFrame()

    @property
    def dataframe(self) -> pd.DataFrame:
        """Get the current DataFrame."""
        return self._df

    @dataframe.setter
    def dataframe(self, df: pd.DataFrame) -> None:
        """Set the DataFrame."""
        self._df = df.copy()
        self._original_df = df.copy()

    def reset(self) -> pd.DataFrame:
        """Reset to original DataFrame."""
        self._df = self._original_df.copy()
        return self._df

    # ========================
    # Find and Replace Operations
    # ========================

    def find(
        self,
        pattern: str,
        columns: Optional[List[str]] = None,
        regex: bool = False,
        case_sensitive: bool = True,
    ) -> pd.DataFrame:
        """
        Find rows matching a pattern.

        Args:
            pattern: Search pattern.
            columns: Columns to search (all if None).
            regex: Whether pattern is a regex.
            case_sensitive: Case sensitivity.

        Returns:
            DataFrame with matching rows.
        """
        if columns is None:
            columns = self._df.columns.tolist()

        mask = pd.Series([False] * len(self._df))

        for col in columns:
            if col not in self._df.columns:
                continue

            col_data = self._df[col].astype(str)

            if regex:
                flags = 0 if case_sensitive else re.IGNORECASE
                col_mask = col_data.str.contains(pattern, regex=True, flags=flags, na=False)
            else:
                if not case_sensitive:
                    col_mask = col_data.str.lower().str.contains(pattern.lower(), na=False)
                else:
                    col_mask = col_data.str.contains(pattern, regex=False, na=False)

            mask = mask | col_mask

        return self._df[mask]

    def find_and_replace(
        self,
        find_pattern: str,
        replace_value: str,
        columns: Optional[List[str]] = None,
        regex: bool = False,
        case_sensitive: bool = True,
        whole_cell: bool = False,
    ) -> Tuple[pd.DataFrame, int]:
        """
        Find and replace values.

        Args:
            find_pattern: Pattern to find.
            replace_value: Replacement value.
            columns: Columns to search (all if None).
            regex: Whether pattern is a regex.
            case_sensitive: Case sensitivity.
            whole_cell: Replace entire cell vs partial match.

        Returns:
            Tuple of (modified DataFrame, replacement count).
        """
        if columns is None:
            columns = self._df.columns.tolist()

        total_replacements = 0

        for col in columns:
            if col not in self._df.columns:
                continue

            original_values = self._df[col].copy()

            if whole_cell:
                if regex:
                    pattern = f"^{find_pattern}$"
                    flags = 0 if case_sensitive else re.IGNORECASE
                    mask = self._df[col].astype(str).str.match(pattern, flags=flags, na=False)
                    self._df.loc[mask, col] = replace_value
                else:
                    if case_sensitive:
                        mask = self._df[col].astype(str) == find_pattern
                    else:
                        mask = self._df[col].astype(str).str.lower() == find_pattern.lower()
                    self._df.loc[mask, col] = replace_value
            else:
                if regex:
                    flags = 0 if case_sensitive else re.IGNORECASE
                    self._df[col] = self._df[col].astype(str).str.replace(
                        find_pattern, replace_value, regex=True, flags=flags
                    )
                else:
                    if case_sensitive:
                        self._df[col] = self._df[col].astype(str).str.replace(
                            find_pattern, replace_value, regex=False
                        )
                    else:
                        # Case-insensitive without regex
                        pattern = re.compile(re.escape(find_pattern), re.IGNORECASE)
                        self._df[col] = self._df[col].astype(str).str.replace(
                            pattern, replace_value, regex=True
                        )

            # Count replacements
            changed_mask = original_values.astype(str) != self._df[col].astype(str)
            total_replacements += changed_mask.sum()

        logger.info(f"Made {total_replacements} replacements")
        return self._df, total_replacements

    # ========================
    # Column Operations
    # ========================

    def add_column(
        self,
        column_name: str,
        default_value: Any = None,
        position: Optional[int] = None,
        formula: Optional[Callable[[pd.DataFrame], pd.Series]] = None,
    ) -> pd.DataFrame:
        """
        Add a new column.

        Args:
            column_name: Name for new column.
            default_value: Default value for all rows.
            position: Column position (end if None).
            formula: Function to calculate column values.

        Returns:
            Modified DataFrame.
        """
        if formula is not None:
            values = formula(self._df)
        else:
            values = default_value

        if position is not None:
            self._df.insert(position, column_name, values)
        else:
            self._df[column_name] = values

        logger.info(f"Added column '{column_name}'")
        return self._df

    def remove_columns(self, columns: List[str]) -> pd.DataFrame:
        """
        Remove columns.

        Args:
            columns: Column names to remove.

        Returns:
            Modified DataFrame.
        """
        existing_cols = [c for c in columns if c in self._df.columns]
        self._df = self._df.drop(columns=existing_cols)
        logger.info(f"Removed {len(existing_cols)} columns")
        return self._df

    def rename_columns(self, mapping: Dict[str, str]) -> pd.DataFrame:
        """
        Rename columns.

        Args:
            mapping: Dictionary of old_name -> new_name.

        Returns:
            Modified DataFrame.
        """
        self._df = self._df.rename(columns=mapping)
        logger.info(f"Renamed {len(mapping)} columns")
        return self._df

    def reorder_columns(self, column_order: List[str]) -> pd.DataFrame:
        """
        Reorder columns.

        Args:
            column_order: List of column names in desired order.

        Returns:
            Modified DataFrame.
        """
        # Add any missing columns at the end
        missing = [c for c in self._df.columns if c not in column_order]
        final_order = column_order + missing
        # Remove non-existent columns
        final_order = [c for c in final_order if c in self._df.columns]
        self._df = self._df[final_order]
        logger.info("Reordered columns")
        return self._df

    def split_column(
        self,
        column: str,
        delimiter: str,
        new_columns: List[str],
        keep_original: bool = False,
    ) -> pd.DataFrame:
        """
        Split a column into multiple columns.

        Args:
            column: Column to split.
            delimiter: Delimiter to split on.
            new_columns: Names for new columns.
            keep_original: Whether to keep original column.

        Returns:
            Modified DataFrame.
        """
        if column not in self._df.columns:
            raise ValueError(f"Column '{column}' not found")

        split_data = self._df[column].astype(str).str.split(delimiter, expand=True)

        # Assign new column names
        for i, new_col in enumerate(new_columns):
            if i < split_data.shape[1]:
                self._df[new_col] = split_data[i]
            else:
                self._df[new_col] = None

        if not keep_original:
            self._df = self._df.drop(columns=[column])

        logger.info(f"Split column '{column}' into {len(new_columns)} columns")
        return self._df

    def merge_columns(
        self,
        columns: List[str],
        new_column: str,
        delimiter: str = " ",
        keep_original: bool = False,
    ) -> pd.DataFrame:
        """
        Merge multiple columns into one.

        Args:
            columns: Columns to merge.
            new_column: Name for merged column.
            delimiter: Delimiter between values.
            keep_original: Whether to keep original columns.

        Returns:
            Modified DataFrame.
        """
        existing_cols = [c for c in columns if c in self._df.columns]

        if not existing_cols:
            raise ValueError("No valid columns to merge")

        self._df[new_column] = self._df[existing_cols].astype(str).agg(delimiter.join, axis=1)

        if not keep_original:
            self._df = self._df.drop(columns=existing_cols)

        logger.info(f"Merged {len(existing_cols)} columns into '{new_column}'")
        return self._df

    # ========================
    # Row Filtering
    # ========================

    def filter_rows(
        self,
        conditions: List[FilterCondition],
        logic: str = "AND",
    ) -> pd.DataFrame:
        """
        Filter rows based on conditions.

        Args:
            conditions: List of filter conditions.
            logic: 'AND' or 'OR' for combining conditions.

        Returns:
            Filtered DataFrame.
        """
        if not conditions:
            return self._df

        masks = []

        for cond in conditions:
            if cond.column not in self._df.columns:
                logger.warning(f"Column '{cond.column}' not found, skipping condition")
                continue

            col = self._df[cond.column]
            mask = self._apply_condition(col, cond)
            masks.append(mask)

        if not masks:
            return self._df

        if logic.upper() == "AND":
            final_mask = masks[0]
            for m in masks[1:]:
                final_mask = final_mask & m
        else:  # OR
            final_mask = masks[0]
            for m in masks[1:]:
                final_mask = final_mask | m

        self._df = self._df[final_mask]
        logger.info(f"Filtered to {len(self._df)} rows")
        return self._df

    def _apply_condition(self, col: pd.Series, cond: FilterCondition) -> pd.Series:
        """Apply a single filter condition to a column."""
        op = cond.operator.lower()

        if op == "eq":
            return col == cond.value
        elif op == "ne":
            return col != cond.value
        elif op == "gt":
            return col > cond.value
        elif op == "lt":
            return col < cond.value
        elif op == "ge":
            return col >= cond.value
        elif op == "le":
            return col <= cond.value
        elif op == "contains":
            if cond.case_sensitive:
                return col.astype(str).str.contains(str(cond.value), na=False)
            else:
                return col.astype(str).str.lower().str.contains(str(cond.value).lower(), na=False)
        elif op == "startswith":
            if cond.case_sensitive:
                return col.astype(str).str.startswith(str(cond.value), na=False)
            else:
                return col.astype(str).str.lower().str.startswith(str(cond.value).lower(), na=False)
        elif op == "endswith":
            if cond.case_sensitive:
                return col.astype(str).str.endswith(str(cond.value), na=False)
            else:
                return col.astype(str).str.lower().str.endswith(str(cond.value).lower(), na=False)
        elif op == "regex":
            flags = 0 if cond.case_sensitive else re.IGNORECASE
            return col.astype(str).str.contains(str(cond.value), regex=True, flags=flags, na=False)
        elif op == "isnull":
            return col.isna()
        elif op == "notnull":
            return col.notna()
        elif op == "in":
            return col.isin(cond.value if isinstance(cond.value, list) else [cond.value])
        elif op == "notin":
            return ~col.isin(cond.value if isinstance(cond.value, list) else [cond.value])
        else:
            raise ValueError(f"Unknown operator: {op}")

    # ========================
    # Sorting
    # ========================

    def sort(
        self,
        columns: List[str],
        orders: Optional[List[SortOrder]] = None,
        na_position: str = "last",
    ) -> pd.DataFrame:
        """
        Sort by multiple columns.

        Args:
            columns: Columns to sort by.
            orders: Sort order for each column (all ascending if None).
            na_position: Where to put NaN values ('first' or 'last').

        Returns:
            Sorted DataFrame.
        """
        if orders is None:
            orders = [SortOrder.ASCENDING] * len(columns)

        ascending = [o == SortOrder.ASCENDING for o in orders]

        self._df = self._df.sort_values(
            by=columns,
            ascending=ascending,
            na_position=na_position,
        ).reset_index(drop=True)

        logger.info(f"Sorted by {columns}")
        return self._df

    # ========================
    # Duplicate Handling
    # ========================

    def find_duplicates(
        self,
        columns: Optional[List[str]] = None,
        keep: str = "first",
    ) -> pd.DataFrame:
        """
        Find duplicate rows.

        Args:
            columns: Columns to check (all if None).
            keep: Which duplicates to mark ('first', 'last', False for all).

        Returns:
            DataFrame with duplicate rows.
        """
        subset = columns if columns else None
        duplicates = self._df[self._df.duplicated(subset=subset, keep=keep)]
        logger.info(f"Found {len(duplicates)} duplicate rows")
        return duplicates

    def remove_duplicates(
        self,
        columns: Optional[List[str]] = None,
        keep: str = "first",
    ) -> Tuple[pd.DataFrame, int]:
        """
        Remove duplicate rows.

        Args:
            columns: Columns to check (all if None).
            keep: Which duplicate to keep ('first', 'last').

        Returns:
            Tuple of (DataFrame without duplicates, count removed).
        """
        original_count = len(self._df)
        subset = columns if columns else None

        self._df = self._df.drop_duplicates(subset=subset, keep=keep).reset_index(drop=True)

        removed = original_count - len(self._df)
        logger.info(f"Removed {removed} duplicate rows")
        return self._df, removed

    # ========================
    # Data Cleaning
    # ========================

    def clean_whitespace(
        self,
        columns: Optional[List[str]] = None,
        trim: bool = True,
        normalize: bool = True,
    ) -> pd.DataFrame:
        """
        Clean whitespace in string columns.

        Args:
            columns: Columns to clean (all string columns if None).
            trim: Strip leading/trailing whitespace.
            normalize: Replace multiple spaces with single space.

        Returns:
            Cleaned DataFrame.
        """
        if columns is None:
            columns = self._df.select_dtypes(include=['object']).columns.tolist()

        for col in columns:
            if col not in self._df.columns:
                continue

            if trim:
                self._df[col] = self._df[col].astype(str).str.strip()

            if normalize:
                self._df[col] = self._df[col].astype(str).str.replace(r'\s+', ' ', regex=True)

        logger.info(f"Cleaned whitespace in {len(columns)} columns")
        return self._df

    def fill_missing(
        self,
        columns: Optional[List[str]] = None,
        method: str = "value",
        value: Any = None,
    ) -> pd.DataFrame:
        """
        Fill missing values.

        Args:
            columns: Columns to fill (all if None).
            method: Fill method ('value', 'ffill', 'bfill', 'mean', 'median', 'mode').
            value: Value to use if method is 'value'.

        Returns:
            DataFrame with filled values.
        """
        if columns is None:
            columns = self._df.columns.tolist()

        for col in columns:
            if col not in self._df.columns:
                continue

            if method == "value":
                self._df[col] = self._df[col].fillna(value)
            elif method == "ffill":
                self._df[col] = self._df[col].ffill()
            elif method == "bfill":
                self._df[col] = self._df[col].bfill()
            elif method == "mean":
                if pd.api.types.is_numeric_dtype(self._df[col]):
                    self._df[col] = self._df[col].fillna(self._df[col].mean())
            elif method == "median":
                if pd.api.types.is_numeric_dtype(self._df[col]):
                    self._df[col] = self._df[col].fillna(self._df[col].median())
            elif method == "mode":
                mode_val = self._df[col].mode()
                if len(mode_val) > 0:
                    self._df[col] = self._df[col].fillna(mode_val[0])

        logger.info(f"Filled missing values in {len(columns)} columns using {method}")
        return self._df

    def convert_types(
        self,
        type_mapping: Dict[str, str],
    ) -> pd.DataFrame:
        """
        Convert column data types.

        Args:
            type_mapping: Dictionary of column -> type.
                         Supported types: 'int', 'float', 'str', 'bool', 'datetime', 'category'

        Returns:
            DataFrame with converted types.
        """
        for col, dtype in type_mapping.items():
            if col not in self._df.columns:
                continue

            try:
                if dtype == "int":
                    self._df[col] = pd.to_numeric(self._df[col], errors="coerce").astype("Int64")
                elif dtype == "float":
                    self._df[col] = pd.to_numeric(self._df[col], errors="coerce")
                elif dtype == "str":
                    self._df[col] = self._df[col].astype(str)
                elif dtype == "bool":
                    self._df[col] = self._df[col].astype(bool)
                elif dtype == "datetime":
                    self._df[col] = pd.to_datetime(self._df[col], errors="coerce")
                elif dtype == "category":
                    self._df[col] = self._df[col].astype("category")
                else:
                    self._df[col] = self._df[col].astype(dtype)

                logger.debug(f"Converted '{col}' to {dtype}")
            except Exception as e:
                logger.warning(f"Could not convert '{col}' to {dtype}: {e}")

        return self._df

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get statistical summary of the data.

        Returns:
            Dictionary with statistics.
        """
        return {
            "row_count": len(self._df),
            "column_count": len(self._df.columns),
            "columns": self._df.columns.tolist(),
            "dtypes": self._df.dtypes.astype(str).to_dict(),
            "missing_values": self._df.isnull().sum().to_dict(),
            "memory_usage_mb": self._df.memory_usage(deep=True).sum() / (1024 * 1024),
            "numeric_summary": self._df.describe().to_dict() if len(self._df.select_dtypes(include=[np.number]).columns) > 0 else {},
        }
