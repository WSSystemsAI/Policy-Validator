"""Data validation utilities."""

from typing import Any, Callable, Dict, List, Optional, Tuple, Union
import pandas as pd
import re
import logging
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class ValidationLevel(Enum):
    """Validation severity level."""
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class ValidationResult:
    """Result of a validation check."""
    valid: bool
    level: ValidationLevel
    message: str
    column: Optional[str] = None
    row_indices: List[int] = field(default_factory=list)
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ValidationRule:
    """A validation rule to apply."""
    name: str
    validator: Callable[[pd.Series], Tuple[bool, List[int], str]]
    level: ValidationLevel = ValidationLevel.ERROR
    columns: Optional[List[str]] = None  # None means apply to all


class DataValidator:
    """
    Data validation engine for spreadsheet data.

    Supports custom validation rules, data type validation,
    format validation, and cross-column validation.
    """

    def __init__(self, df: Optional[pd.DataFrame] = None):
        """
        Initialize validator.

        Args:
            df: DataFrame to validate.
        """
        self._df = df
        self._rules: List[ValidationRule] = []
        self._results: List[ValidationResult] = []

    @property
    def dataframe(self) -> Optional[pd.DataFrame]:
        """Get the current DataFrame."""
        return self._df

    @dataframe.setter
    def dataframe(self, df: pd.DataFrame) -> None:
        """Set the DataFrame."""
        self._df = df
        self._results = []

    def add_rule(self, rule: ValidationRule) -> None:
        """Add a validation rule."""
        self._rules.append(rule)

    def clear_rules(self) -> None:
        """Clear all validation rules."""
        self._rules = []

    def validate(self) -> List[ValidationResult]:
        """
        Run all validation rules.

        Returns:
            List of ValidationResult objects.
        """
        if self._df is None:
            return [ValidationResult(
                valid=False,
                level=ValidationLevel.ERROR,
                message="No DataFrame to validate"
            )]

        self._results = []

        for rule in self._rules:
            columns = rule.columns if rule.columns else self._df.columns.tolist()

            for col in columns:
                if col not in self._df.columns:
                    continue

                try:
                    valid, invalid_rows, message = rule.validator(self._df[col])
                    result = ValidationResult(
                        valid=valid,
                        level=rule.level,
                        message=f"{rule.name}: {message}" if message else rule.name,
                        column=col,
                        row_indices=invalid_rows,
                    )
                    self._results.append(result)
                except Exception as e:
                    self._results.append(ValidationResult(
                        valid=False,
                        level=ValidationLevel.ERROR,
                        message=f"Validation error in {rule.name}: {str(e)}",
                        column=col,
                    ))

        return self._results

    def get_summary(self) -> Dict[str, Any]:
        """
        Get validation summary.

        Returns:
            Dictionary with validation summary.
        """
        if not self._results:
            self.validate()

        errors = [r for r in self._results if r.level == ValidationLevel.ERROR and not r.valid]
        warnings = [r for r in self._results if r.level == ValidationLevel.WARNING and not r.valid]

        return {
            "total_rules": len(self._rules),
            "total_checks": len(self._results),
            "passed": sum(1 for r in self._results if r.valid),
            "failed": sum(1 for r in self._results if not r.valid),
            "errors": len(errors),
            "warnings": len(warnings),
            "error_details": [{"column": r.column, "message": r.message, "rows": len(r.row_indices)} for r in errors],
            "warning_details": [{"column": r.column, "message": r.message, "rows": len(r.row_indices)} for r in warnings],
        }

    def is_valid(self) -> bool:
        """Check if all validations passed (ignoring warnings)."""
        if not self._results:
            self.validate()
        return all(r.valid for r in self._results if r.level == ValidationLevel.ERROR)

    # ========================
    # Built-in Validators
    # ========================

    @staticmethod
    def not_null_validator(col: pd.Series) -> Tuple[bool, List[int], str]:
        """Validate that column has no null values."""
        null_mask = col.isna()
        invalid_rows = null_mask[null_mask].index.tolist()
        valid = len(invalid_rows) == 0
        message = f"{len(invalid_rows)} null values found" if not valid else "No null values"
        return valid, invalid_rows, message

    @staticmethod
    def unique_validator(col: pd.Series) -> Tuple[bool, List[int], str]:
        """Validate that column values are unique."""
        duplicated = col.duplicated(keep=False)
        invalid_rows = duplicated[duplicated].index.tolist()
        valid = len(invalid_rows) == 0
        message = f"{len(invalid_rows)} duplicate values found" if not valid else "All values unique"
        return valid, invalid_rows, message

    @staticmethod
    def numeric_validator(col: pd.Series) -> Tuple[bool, List[int], str]:
        """Validate that column contains numeric values."""
        numeric = pd.to_numeric(col, errors="coerce")
        invalid_mask = numeric.isna() & col.notna()
        invalid_rows = invalid_mask[invalid_mask].index.tolist()
        valid = len(invalid_rows) == 0
        message = f"{len(invalid_rows)} non-numeric values found" if not valid else "All values numeric"
        return valid, invalid_rows, message

    @staticmethod
    def email_validator(col: pd.Series) -> Tuple[bool, List[int], str]:
        """Validate email format."""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        valid_mask = col.astype(str).str.match(email_pattern, na=False) | col.isna()
        invalid_rows = (~valid_mask).index[~valid_mask].tolist()
        valid = len(invalid_rows) == 0
        message = f"{len(invalid_rows)} invalid email addresses" if not valid else "All emails valid"
        return valid, invalid_rows, message

    @staticmethod
    def phone_validator(col: pd.Series) -> Tuple[bool, List[int], str]:
        """Validate phone number format (basic)."""
        phone_pattern = r'^[\d\s\-\+\(\)]{7,20}$'
        valid_mask = col.astype(str).str.match(phone_pattern, na=False) | col.isna()
        invalid_rows = (~valid_mask).index[~valid_mask].tolist()
        valid = len(invalid_rows) == 0
        message = f"{len(invalid_rows)} invalid phone numbers" if not valid else "All phone numbers valid"
        return valid, invalid_rows, message

    @staticmethod
    def date_validator(col: pd.Series) -> Tuple[bool, List[int], str]:
        """Validate that values can be parsed as dates."""
        dates = pd.to_datetime(col, errors="coerce")
        invalid_mask = dates.isna() & col.notna()
        invalid_rows = invalid_mask[invalid_mask].index.tolist()
        valid = len(invalid_rows) == 0
        message = f"{len(invalid_rows)} invalid date values" if not valid else "All values are valid dates"
        return valid, invalid_rows, message

    @staticmethod
    def range_validator(min_val: float, max_val: float) -> Callable:
        """Create a range validator."""
        def validator(col: pd.Series) -> Tuple[bool, List[int], str]:
            numeric = pd.to_numeric(col, errors="coerce")
            invalid_mask = ((numeric < min_val) | (numeric > max_val)) & numeric.notna()
            invalid_rows = invalid_mask[invalid_mask].index.tolist()
            valid = len(invalid_rows) == 0
            message = f"{len(invalid_rows)} values outside range [{min_val}, {max_val}]" if not valid else "All values in range"
            return valid, invalid_rows, message
        return validator

    @staticmethod
    def length_validator(min_len: int = 0, max_len: int = float('inf')) -> Callable:
        """Create a string length validator."""
        def validator(col: pd.Series) -> Tuple[bool, List[int], str]:
            lengths = col.astype(str).str.len()
            invalid_mask = ((lengths < min_len) | (lengths > max_len)) & col.notna()
            invalid_rows = invalid_mask[invalid_mask].index.tolist()
            valid = len(invalid_rows) == 0
            message = f"{len(invalid_rows)} values with invalid length" if not valid else "All values have valid length"
            return valid, invalid_rows, message
        return validator

    @staticmethod
    def regex_validator(pattern: str, flags: int = 0) -> Callable:
        """Create a regex pattern validator."""
        def validator(col: pd.Series) -> Tuple[bool, List[int], str]:
            valid_mask = col.astype(str).str.match(pattern, flags=flags, na=False) | col.isna()
            invalid_rows = (~valid_mask).index[~valid_mask].tolist()
            valid = len(invalid_rows) == 0
            message = f"{len(invalid_rows)} values don't match pattern" if not valid else "All values match pattern"
            return valid, invalid_rows, message
        return validator

    @staticmethod
    def in_list_validator(valid_values: List[Any]) -> Callable:
        """Create a validator for values in a list."""
        def validator(col: pd.Series) -> Tuple[bool, List[int], str]:
            invalid_mask = ~col.isin(valid_values) & col.notna()
            invalid_rows = invalid_mask[invalid_mask].index.tolist()
            valid = len(invalid_rows) == 0
            message = f"{len(invalid_rows)} values not in allowed list" if not valid else "All values in allowed list"
            return valid, invalid_rows, message
        return validator

    # ========================
    # Convenience Methods
    # ========================

    def require_not_null(self, columns: List[str], level: ValidationLevel = ValidationLevel.ERROR) -> "DataValidator":
        """Add not-null validation for columns."""
        self.add_rule(ValidationRule(
            name="Not Null Check",
            validator=self.not_null_validator,
            level=level,
            columns=columns
        ))
        return self

    def require_unique(self, columns: List[str], level: ValidationLevel = ValidationLevel.ERROR) -> "DataValidator":
        """Add uniqueness validation for columns."""
        self.add_rule(ValidationRule(
            name="Uniqueness Check",
            validator=self.unique_validator,
            level=level,
            columns=columns
        ))
        return self

    def require_numeric(self, columns: List[str], level: ValidationLevel = ValidationLevel.ERROR) -> "DataValidator":
        """Add numeric validation for columns."""
        self.add_rule(ValidationRule(
            name="Numeric Check",
            validator=self.numeric_validator,
            level=level,
            columns=columns
        ))
        return self

    def require_email(self, columns: List[str], level: ValidationLevel = ValidationLevel.WARNING) -> "DataValidator":
        """Add email validation for columns."""
        self.add_rule(ValidationRule(
            name="Email Format Check",
            validator=self.email_validator,
            level=level,
            columns=columns
        ))
        return self

    def require_date(self, columns: List[str], level: ValidationLevel = ValidationLevel.ERROR) -> "DataValidator":
        """Add date validation for columns."""
        self.add_rule(ValidationRule(
            name="Date Format Check",
            validator=self.date_validator,
            level=level,
            columns=columns
        ))
        return self

    def require_range(
        self,
        columns: List[str],
        min_val: float,
        max_val: float,
        level: ValidationLevel = ValidationLevel.ERROR
    ) -> "DataValidator":
        """Add range validation for columns."""
        self.add_rule(ValidationRule(
            name=f"Range Check [{min_val}, {max_val}]",
            validator=self.range_validator(min_val, max_val),
            level=level,
            columns=columns
        ))
        return self

    def require_length(
        self,
        columns: List[str],
        min_len: int = 0,
        max_len: int = float('inf'),
        level: ValidationLevel = ValidationLevel.ERROR
    ) -> "DataValidator":
        """Add length validation for columns."""
        self.add_rule(ValidationRule(
            name=f"Length Check [{min_len}, {max_len}]",
            validator=self.length_validator(min_len, max_len),
            level=level,
            columns=columns
        ))
        return self

    def require_pattern(
        self,
        columns: List[str],
        pattern: str,
        level: ValidationLevel = ValidationLevel.ERROR
    ) -> "DataValidator":
        """Add pattern validation for columns."""
        self.add_rule(ValidationRule(
            name=f"Pattern Check",
            validator=self.regex_validator(pattern),
            level=level,
            columns=columns
        ))
        return self

    def require_in_list(
        self,
        columns: List[str],
        valid_values: List[Any],
        level: ValidationLevel = ValidationLevel.ERROR
    ) -> "DataValidator":
        """Add list membership validation for columns."""
        self.add_rule(ValidationRule(
            name="Allowed Values Check",
            validator=self.in_list_validator(valid_values),
            level=level,
            columns=columns
        ))
        return self
