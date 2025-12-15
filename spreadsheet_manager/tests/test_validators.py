"""Tests for DataValidator class."""

import pytest
import pandas as pd
import numpy as np

from src.operations.validators import DataValidator, ValidationLevel, ValidationRule


@pytest.fixture
def sample_df():
    """Create sample DataFrame for testing."""
    return pd.DataFrame({
        "id": [1, 2, 3, 4, 5],
        "email": ["alice@test.com", "bob@test.com", "invalid-email", "david@test.com", "eve@test.com"],
        "age": [25, 30, "invalid", 28, 32],
        "name": ["Alice", "Bob", None, "David", "Eve"],
        "score": [85, 92, 78, 105, 88],  # 105 is out of range 0-100
    })


@pytest.fixture
def validator(sample_df):
    """Create DataValidator instance."""
    return DataValidator(sample_df)


class TestBuiltInValidators:
    """Tests for built-in validators."""

    def test_not_null_validator_pass(self):
        """Test not null validator with no nulls."""
        series = pd.Series([1, 2, 3, 4, 5])
        valid, invalid_rows, message = DataValidator.not_null_validator(series)
        assert valid is True
        assert len(invalid_rows) == 0

    def test_not_null_validator_fail(self):
        """Test not null validator with nulls."""
        series = pd.Series([1, None, 3, None, 5])
        valid, invalid_rows, message = DataValidator.not_null_validator(series)
        assert valid is False
        assert len(invalid_rows) == 2

    def test_unique_validator_pass(self):
        """Test unique validator with unique values."""
        series = pd.Series([1, 2, 3, 4, 5])
        valid, invalid_rows, message = DataValidator.unique_validator(series)
        assert valid is True

    def test_unique_validator_fail(self):
        """Test unique validator with duplicates."""
        series = pd.Series([1, 2, 2, 3, 3])
        valid, invalid_rows, message = DataValidator.unique_validator(series)
        assert valid is False
        assert len(invalid_rows) == 4  # All duplicated values marked

    def test_numeric_validator_pass(self):
        """Test numeric validator with numeric values."""
        series = pd.Series([1, 2.5, 3, 4, 5])
        valid, invalid_rows, message = DataValidator.numeric_validator(series)
        assert valid is True

    def test_numeric_validator_fail(self):
        """Test numeric validator with non-numeric values."""
        series = pd.Series([1, "text", 3, "invalid", 5])
        valid, invalid_rows, message = DataValidator.numeric_validator(series)
        assert valid is False
        assert len(invalid_rows) == 2

    def test_email_validator_pass(self):
        """Test email validator with valid emails."""
        series = pd.Series(["test@example.com", "user@domain.org", "name@site.net"])
        valid, invalid_rows, message = DataValidator.email_validator(series)
        assert valid is True

    def test_email_validator_fail(self):
        """Test email validator with invalid emails."""
        series = pd.Series(["test@example.com", "invalid-email", "missing@", "@nodomain.com"])
        valid, invalid_rows, message = DataValidator.email_validator(series)
        assert valid is False

    def test_date_validator_pass(self):
        """Test date validator with valid dates."""
        series = pd.Series(["2023-01-01", "2023-12-31", "01/15/2023"])
        valid, invalid_rows, message = DataValidator.date_validator(series)
        assert valid is True

    def test_date_validator_fail(self):
        """Test date validator with invalid dates."""
        series = pd.Series(["2023-01-01", "not-a-date", "invalid"])
        valid, invalid_rows, message = DataValidator.date_validator(series)
        assert valid is False

    def test_range_validator_pass(self):
        """Test range validator within range."""
        validator_func = DataValidator.range_validator(0, 100)
        series = pd.Series([10, 50, 75, 100, 0])
        valid, invalid_rows, message = validator_func(series)
        assert valid is True

    def test_range_validator_fail(self):
        """Test range validator outside range."""
        validator_func = DataValidator.range_validator(0, 100)
        series = pd.Series([10, 50, 150, -10, 75])
        valid, invalid_rows, message = validator_func(series)
        assert valid is False
        assert len(invalid_rows) == 2

    def test_length_validator_pass(self):
        """Test length validator with valid lengths."""
        validator_func = DataValidator.length_validator(2, 10)
        series = pd.Series(["abc", "hello", "test"])
        valid, invalid_rows, message = validator_func(series)
        assert valid is True

    def test_length_validator_fail(self):
        """Test length validator with invalid lengths."""
        validator_func = DataValidator.length_validator(3, 5)
        series = pd.Series(["ab", "hello", "toolongstring"])
        valid, invalid_rows, message = validator_func(series)
        assert valid is False

    def test_regex_validator_pass(self):
        """Test regex validator with matching pattern."""
        validator_func = DataValidator.regex_validator(r"^\d{3}-\d{4}$")
        series = pd.Series(["123-4567", "890-1234", "456-7890"])
        valid, invalid_rows, message = validator_func(series)
        assert valid is True

    def test_regex_validator_fail(self):
        """Test regex validator with non-matching pattern."""
        validator_func = DataValidator.regex_validator(r"^\d{3}-\d{4}$")
        series = pd.Series(["123-4567", "12-34567", "invalid"])
        valid, invalid_rows, message = validator_func(series)
        assert valid is False

    def test_in_list_validator_pass(self):
        """Test in list validator with valid values."""
        validator_func = DataValidator.in_list_validator(["A", "B", "C"])
        series = pd.Series(["A", "B", "C", "A"])
        valid, invalid_rows, message = validator_func(series)
        assert valid is True

    def test_in_list_validator_fail(self):
        """Test in list validator with invalid values."""
        validator_func = DataValidator.in_list_validator(["A", "B", "C"])
        series = pd.Series(["A", "B", "D", "E"])
        valid, invalid_rows, message = validator_func(series)
        assert valid is False
        assert len(invalid_rows) == 2


class TestDataValidatorMethods:
    """Tests for DataValidator convenience methods."""

    def test_require_not_null(self, validator):
        """Test require_not_null method."""
        validator.require_not_null(["name"])
        validator.validate()
        summary = validator.get_summary()
        assert summary["failed"] >= 1  # name has one null

    def test_require_unique(self, validator):
        """Test require_unique method."""
        validator.require_unique(["id"])
        validator.validate()
        assert validator.is_valid()

    def test_require_numeric(self, validator):
        """Test require_numeric method."""
        validator.require_numeric(["age"])
        validator.validate()
        summary = validator.get_summary()
        assert summary["failed"] >= 1  # age has "invalid"

    def test_require_email(self, validator):
        """Test require_email method."""
        validator.require_email(["email"])
        validator.validate()
        summary = validator.get_summary()
        assert summary["failed"] >= 1  # has invalid email

    def test_require_range(self, validator):
        """Test require_range method."""
        validator.require_range(["score"], 0, 100)
        validator.validate()
        summary = validator.get_summary()
        assert summary["failed"] >= 1  # 105 is out of range

    def test_chained_validation(self, validator):
        """Test chaining validation methods."""
        validator.require_not_null(["id"]).require_unique(["id"]).require_numeric(["id"])
        validator.validate()
        summary = validator.get_summary()
        assert summary["total_checks"] >= 3

    def test_clear_rules(self, validator):
        """Test clearing validation rules."""
        validator.require_not_null(["id"])
        validator.clear_rules()
        validator.validate()
        summary = validator.get_summary()
        assert summary["total_rules"] == 0


class TestValidationSummary:
    """Tests for validation summary."""

    def test_get_summary(self, sample_df):
        """Test get_summary method."""
        validator = DataValidator(sample_df)
        validator.require_not_null(["name"])
        validator.require_numeric(["age"])
        validator.require_range(["score"], 0, 100)
        validator.validate()

        summary = validator.get_summary()

        assert "total_rules" in summary
        assert "total_checks" in summary
        assert "passed" in summary
        assert "failed" in summary
        assert "errors" in summary
        assert "error_details" in summary

    def test_is_valid_true(self):
        """Test is_valid returns True for valid data."""
        df = pd.DataFrame({"id": [1, 2, 3], "name": ["A", "B", "C"]})
        validator = DataValidator(df)
        validator.require_not_null(["id", "name"])
        validator.validate()
        assert validator.is_valid() is True

    def test_is_valid_false(self, sample_df):
        """Test is_valid returns False for invalid data."""
        validator = DataValidator(sample_df)
        validator.require_not_null(["name"])
        validator.validate()
        assert validator.is_valid() is False


class TestValidationRule:
    """Tests for ValidationRule class."""

    def test_validation_rule_creation(self):
        """Test creating a validation rule."""
        rule = ValidationRule(
            name="Test Rule",
            validator=DataValidator.not_null_validator,
            level=ValidationLevel.ERROR,
            columns=["col1", "col2"]
        )
        assert rule.name == "Test Rule"
        assert rule.level == ValidationLevel.ERROR
        assert rule.columns == ["col1", "col2"]

    def test_custom_validator(self):
        """Test using a custom validator function."""
        def custom_validator(series):
            # Check if all values start with 'A'
            valid_mask = series.astype(str).str.startswith("A")
            invalid_rows = (~valid_mask).index[~valid_mask].tolist()
            valid = len(invalid_rows) == 0
            message = f"{len(invalid_rows)} values don't start with 'A'"
            return valid, invalid_rows, message

        df = pd.DataFrame({"name": ["Alice", "Anna", "Bob", "Amy"]})
        validator = DataValidator(df)
        validator.add_rule(ValidationRule(
            name="Starts with A",
            validator=custom_validator,
            columns=["name"]
        ))
        validator.validate()
        summary = validator.get_summary()
        assert summary["failed"] >= 1  # Bob doesn't start with A
