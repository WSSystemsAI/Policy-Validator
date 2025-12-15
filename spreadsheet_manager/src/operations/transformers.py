"""Data transformation utilities."""

from typing import Any, Callable, Dict, List, Optional, Union
import pandas as pd
import numpy as np
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class DataTransformer:
    """
    Data transformation engine for spreadsheet data.

    Provides aggregation, pivoting, melting, and custom transformations.
    """

    def __init__(self, df: Optional[pd.DataFrame] = None):
        """
        Initialize transformer.

        Args:
            df: DataFrame to transform.
        """
        self._df = df.copy() if df is not None else pd.DataFrame()

    @property
    def dataframe(self) -> pd.DataFrame:
        """Get the current DataFrame."""
        return self._df

    @dataframe.setter
    def dataframe(self, df: pd.DataFrame) -> None:
        """Set the DataFrame."""
        self._df = df.copy()

    # ========================
    # Aggregation Operations
    # ========================

    def aggregate(
        self,
        group_by: List[str],
        aggregations: Dict[str, Union[str, List[str], Callable]],
    ) -> pd.DataFrame:
        """
        Aggregate data by groups.

        Args:
            group_by: Columns to group by.
            aggregations: Dict of column -> aggregation function(s).
                         Functions can be: 'sum', 'mean', 'min', 'max', 'count', 'first', 'last', etc.

        Returns:
            Aggregated DataFrame.
        """
        result = self._df.groupby(group_by, as_index=False).agg(aggregations)

        # Flatten column names if multi-level
        if isinstance(result.columns, pd.MultiIndex):
            result.columns = ['_'.join(col).strip('_') for col in result.columns.values]

        logger.info(f"Aggregated data: {len(self._df)} rows -> {len(result)} rows")
        return result

    def pivot(
        self,
        index: Union[str, List[str]],
        columns: str,
        values: Union[str, List[str]],
        aggfunc: str = "first",
        fill_value: Any = None,
    ) -> pd.DataFrame:
        """
        Create pivot table.

        Args:
            index: Column(s) for pivot index.
            columns: Column for pivot columns.
            values: Column(s) for pivot values.
            aggfunc: Aggregation function.
            fill_value: Value to fill missing cells.

        Returns:
            Pivoted DataFrame.
        """
        result = pd.pivot_table(
            self._df,
            index=index,
            columns=columns,
            values=values,
            aggfunc=aggfunc,
            fill_value=fill_value,
        ).reset_index()

        # Flatten column names if multi-level
        if isinstance(result.columns, pd.MultiIndex):
            result.columns = ['_'.join(str(c) for c in col).strip('_') for col in result.columns.values]

        logger.info(f"Created pivot table: {result.shape}")
        return result

    def unpivot(
        self,
        id_vars: List[str],
        value_vars: Optional[List[str]] = None,
        var_name: str = "variable",
        value_name: str = "value",
    ) -> pd.DataFrame:
        """
        Unpivot (melt) DataFrame.

        Args:
            id_vars: Columns to keep as identifiers.
            value_vars: Columns to unpivot (all others if None).
            var_name: Name for variable column.
            value_name: Name for value column.

        Returns:
            Unpivoted DataFrame.
        """
        result = pd.melt(
            self._df,
            id_vars=id_vars,
            value_vars=value_vars,
            var_name=var_name,
            value_name=value_name,
        )

        logger.info(f"Unpivoted data: {self._df.shape} -> {result.shape}")
        return result

    # ========================
    # Join Operations
    # ========================

    def join(
        self,
        other: pd.DataFrame,
        on: Union[str, List[str]],
        how: str = "inner",
        suffixes: tuple = ("_left", "_right"),
    ) -> pd.DataFrame:
        """
        Join with another DataFrame.

        Args:
            other: DataFrame to join with.
            on: Column(s) to join on.
            how: Join type ('inner', 'left', 'right', 'outer').
            suffixes: Suffixes for overlapping columns.

        Returns:
            Joined DataFrame.
        """
        result = self._df.merge(
            other,
            on=on,
            how=how,
            suffixes=suffixes,
        )

        logger.info(f"Joined data: {len(self._df)} + {len(other)} -> {len(result)} rows")
        return result

    def concat(
        self,
        others: List[pd.DataFrame],
        axis: int = 0,
        ignore_index: bool = True,
    ) -> pd.DataFrame:
        """
        Concatenate with other DataFrames.

        Args:
            others: DataFrames to concatenate.
            axis: 0 for rows, 1 for columns.
            ignore_index: Reset index after concatenation.

        Returns:
            Concatenated DataFrame.
        """
        all_dfs = [self._df] + others
        result = pd.concat(all_dfs, axis=axis, ignore_index=ignore_index)

        logger.info(f"Concatenated {len(all_dfs)} DataFrames: {result.shape}")
        return result

    # ========================
    # String Transformations
    # ========================

    def transform_strings(
        self,
        columns: List[str],
        operation: str,
        **kwargs
    ) -> pd.DataFrame:
        """
        Apply string transformation to columns.

        Args:
            columns: Columns to transform.
            operation: Operation type ('upper', 'lower', 'title', 'capitalize',
                      'strip', 'lstrip', 'rstrip', 'replace', 'extract', 'split').
            **kwargs: Additional arguments for the operation.

        Returns:
            Transformed DataFrame.
        """
        result = self._df.copy()

        for col in columns:
            if col not in result.columns:
                continue

            str_col = result[col].astype(str)

            if operation == "upper":
                result[col] = str_col.str.upper()
            elif operation == "lower":
                result[col] = str_col.str.lower()
            elif operation == "title":
                result[col] = str_col.str.title()
            elif operation == "capitalize":
                result[col] = str_col.str.capitalize()
            elif operation == "strip":
                result[col] = str_col.str.strip(kwargs.get("chars"))
            elif operation == "lstrip":
                result[col] = str_col.str.lstrip(kwargs.get("chars"))
            elif operation == "rstrip":
                result[col] = str_col.str.rstrip(kwargs.get("chars"))
            elif operation == "replace":
                result[col] = str_col.str.replace(
                    kwargs.get("pattern", ""),
                    kwargs.get("replacement", ""),
                    regex=kwargs.get("regex", False)
                )
            elif operation == "extract":
                result[col] = str_col.str.extract(kwargs.get("pattern", "(.*)"))[0]
            elif operation == "pad":
                result[col] = str_col.str.pad(
                    width=kwargs.get("width", 10),
                    side=kwargs.get("side", "left"),
                    fillchar=kwargs.get("fillchar", " ")
                )

        logger.info(f"Applied '{operation}' to {len(columns)} columns")
        return result

    # ========================
    # Numeric Transformations
    # ========================

    def transform_numeric(
        self,
        columns: List[str],
        operation: str,
        **kwargs
    ) -> pd.DataFrame:
        """
        Apply numeric transformation to columns.

        Args:
            columns: Columns to transform.
            operation: Operation type ('round', 'floor', 'ceil', 'abs',
                      'log', 'exp', 'sqrt', 'normalize', 'standardize', 'scale').
            **kwargs: Additional arguments.

        Returns:
            Transformed DataFrame.
        """
        result = self._df.copy()

        for col in columns:
            if col not in result.columns:
                continue

            numeric_col = pd.to_numeric(result[col], errors="coerce")

            if operation == "round":
                result[col] = numeric_col.round(kwargs.get("decimals", 2))
            elif operation == "floor":
                result[col] = np.floor(numeric_col)
            elif operation == "ceil":
                result[col] = np.ceil(numeric_col)
            elif operation == "abs":
                result[col] = numeric_col.abs()
            elif operation == "log":
                result[col] = np.log(numeric_col + kwargs.get("offset", 1))
            elif operation == "exp":
                result[col] = np.exp(numeric_col)
            elif operation == "sqrt":
                result[col] = np.sqrt(numeric_col)
            elif operation == "normalize":
                min_val = numeric_col.min()
                max_val = numeric_col.max()
                if max_val != min_val:
                    result[col] = (numeric_col - min_val) / (max_val - min_val)
            elif operation == "standardize":
                mean_val = numeric_col.mean()
                std_val = numeric_col.std()
                if std_val != 0:
                    result[col] = (numeric_col - mean_val) / std_val
            elif operation == "scale":
                result[col] = numeric_col * kwargs.get("factor", 1)

        logger.info(f"Applied '{operation}' to {len(columns)} columns")
        return result

    # ========================
    # Date Transformations
    # ========================

    def transform_dates(
        self,
        columns: List[str],
        operation: str,
        **kwargs
    ) -> pd.DataFrame:
        """
        Apply date transformation to columns.

        Args:
            columns: Columns to transform.
            operation: Operation type ('extract_year', 'extract_month', 'extract_day',
                      'extract_weekday', 'extract_quarter', 'format', 'add_days').
            **kwargs: Additional arguments.

        Returns:
            Transformed DataFrame.
        """
        result = self._df.copy()

        for col in columns:
            if col not in result.columns:
                continue

            date_col = pd.to_datetime(result[col], errors="coerce")

            if operation == "extract_year":
                result[f"{col}_year"] = date_col.dt.year
            elif operation == "extract_month":
                result[f"{col}_month"] = date_col.dt.month
            elif operation == "extract_day":
                result[f"{col}_day"] = date_col.dt.day
            elif operation == "extract_weekday":
                result[f"{col}_weekday"] = date_col.dt.day_name()
            elif operation == "extract_quarter":
                result[f"{col}_quarter"] = date_col.dt.quarter
            elif operation == "extract_week":
                result[f"{col}_week"] = date_col.dt.isocalendar().week
            elif operation == "format":
                result[col] = date_col.dt.strftime(kwargs.get("format", "%Y-%m-%d"))
            elif operation == "add_days":
                result[col] = date_col + pd.Timedelta(days=kwargs.get("days", 0))
            elif operation == "to_epoch":
                result[col] = date_col.astype(np.int64) // 10**9

        logger.info(f"Applied date '{operation}' to {len(columns)} columns")
        return result

    # ========================
    # Custom Transformations
    # ========================

    def apply_function(
        self,
        columns: List[str],
        func: Callable,
        new_column: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Apply custom function to columns.

        Args:
            columns: Columns to apply function to.
            func: Function to apply.
            new_column: Optional new column name for result.

        Returns:
            Transformed DataFrame.
        """
        result = self._df.copy()

        for col in columns:
            if col not in result.columns:
                continue

            target_col = new_column if new_column and len(columns) == 1 else col
            result[target_col] = result[col].apply(func)

        logger.info(f"Applied custom function to {len(columns)} columns")
        return result

    def apply_row_function(
        self,
        func: Callable[[pd.Series], Any],
        new_column: str,
    ) -> pd.DataFrame:
        """
        Apply function to each row.

        Args:
            func: Function that takes a row Series and returns a value.
            new_column: Name for the result column.

        Returns:
            Transformed DataFrame.
        """
        result = self._df.copy()
        result[new_column] = result.apply(func, axis=1)

        logger.info(f"Applied row function, created column '{new_column}'")
        return result

    def calculate_column(
        self,
        expression: str,
        new_column: str,
    ) -> pd.DataFrame:
        """
        Create new column using expression.

        Args:
            expression: Python expression using column names.
                       Example: "col_a + col_b * 2"
            new_column: Name for the result column.

        Returns:
            Transformed DataFrame with new column.
        """
        result = self._df.copy()

        try:
            result[new_column] = result.eval(expression)
            logger.info(f"Created column '{new_column}' from expression")
        except Exception as e:
            logger.error(f"Error evaluating expression: {e}")
            raise

        return result

    # ========================
    # Binning and Categorization
    # ========================

    def bin_numeric(
        self,
        column: str,
        bins: Union[int, List[float]],
        labels: Optional[List[str]] = None,
        new_column: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Bin numeric values into categories.

        Args:
            column: Column to bin.
            bins: Number of bins or bin edges.
            labels: Labels for bins.
            new_column: Name for binned column (default: column_binned).

        Returns:
            DataFrame with binned column.
        """
        result = self._df.copy()
        target_col = new_column or f"{column}_binned"

        result[target_col] = pd.cut(
            result[column],
            bins=bins,
            labels=labels,
            include_lowest=True,
        )

        logger.info(f"Binned column '{column}' into '{target_col}'")
        return result

    def quantile_bin(
        self,
        column: str,
        quantiles: int = 4,
        labels: Optional[List[str]] = None,
        new_column: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Bin numeric values into quantiles.

        Args:
            column: Column to bin.
            quantiles: Number of quantiles.
            labels: Labels for quantiles.
            new_column: Name for binned column.

        Returns:
            DataFrame with quantile-binned column.
        """
        result = self._df.copy()
        target_col = new_column or f"{column}_quantile"

        result[target_col] = pd.qcut(
            result[column],
            q=quantiles,
            labels=labels,
            duplicates="drop",
        )

        logger.info(f"Quantile-binned column '{column}' into '{target_col}'")
        return result

    # ========================
    # Window Functions
    # ========================

    def rolling_aggregate(
        self,
        column: str,
        window: int,
        function: str = "mean",
        new_column: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Apply rolling window aggregation.

        Args:
            column: Column to aggregate.
            window: Window size.
            function: Aggregation function ('mean', 'sum', 'min', 'max', 'std').
            new_column: Name for result column.

        Returns:
            DataFrame with rolling aggregate.
        """
        result = self._df.copy()
        target_col = new_column or f"{column}_rolling_{function}_{window}"

        rolling = result[column].rolling(window=window)

        if function == "mean":
            result[target_col] = rolling.mean()
        elif function == "sum":
            result[target_col] = rolling.sum()
        elif function == "min":
            result[target_col] = rolling.min()
        elif function == "max":
            result[target_col] = rolling.max()
        elif function == "std":
            result[target_col] = rolling.std()

        logger.info(f"Applied rolling {function} to '{column}'")
        return result

    def lag_column(
        self,
        column: str,
        periods: int = 1,
        new_column: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Create lagged column.

        Args:
            column: Column to lag.
            periods: Number of periods to lag.
            new_column: Name for lagged column.

        Returns:
            DataFrame with lagged column.
        """
        result = self._df.copy()
        target_col = new_column or f"{column}_lag_{periods}"

        result[target_col] = result[column].shift(periods)

        logger.info(f"Created lag-{periods} column from '{column}'")
        return result

    def cumulative(
        self,
        column: str,
        function: str = "sum",
        new_column: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Create cumulative column.

        Args:
            column: Column for cumulative operation.
            function: Cumulative function ('sum', 'max', 'min', 'prod').
            new_column: Name for result column.

        Returns:
            DataFrame with cumulative column.
        """
        result = self._df.copy()
        target_col = new_column or f"{column}_cum_{function}"

        if function == "sum":
            result[target_col] = result[column].cumsum()
        elif function == "max":
            result[target_col] = result[column].cummax()
        elif function == "min":
            result[target_col] = result[column].cummin()
        elif function == "prod":
            result[target_col] = result[column].cumprod()

        logger.info(f"Created cumulative {function} column from '{column}'")
        return result
