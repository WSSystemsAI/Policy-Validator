"""Tests for DataManipulator class."""

import pytest
import pandas as pd
import numpy as np

from src.operations.data_manipulator import DataManipulator, FilterCondition, SortOrder


@pytest.fixture
def sample_df():
    """Create sample DataFrame for testing."""
    return pd.DataFrame({
        "name": ["Alice", "Bob", "Charlie", "David", "Eve"],
        "age": [25, 30, 35, 28, 32],
        "city": ["New York", "Los Angeles", "Chicago", "New York", "Boston"],
        "salary": [50000, 60000, 75000, 55000, 65000],
        "email": ["alice@test.com", "bob@test.com", "charlie@test.com", "david@test.com", "eve@test.com"],
    })


@pytest.fixture
def manipulator(sample_df):
    """Create DataManipulator instance."""
    return DataManipulator(sample_df)


class TestFindAndReplace:
    """Tests for find and replace functionality."""

    def test_simple_replace(self, manipulator):
        """Test simple string replacement."""
        df, count = manipulator.find_and_replace("New York", "NYC")
        assert count > 0
        assert "NYC" in df["city"].values
        assert "New York" not in df["city"].values

    def test_regex_replace(self, manipulator):
        """Test regex replacement."""
        df, count = manipulator.find_and_replace(r"@test\.com", "@example.com", regex=True)
        assert count == 5
        assert all("@example.com" in email for email in df["email"])

    def test_case_insensitive_replace(self, manipulator):
        """Test case-insensitive replacement."""
        df, count = manipulator.find_and_replace("alice", "ALICE", case_sensitive=False)
        assert count >= 1

    def test_column_specific_replace(self, manipulator):
        """Test replacement in specific columns."""
        df, count = manipulator.find_and_replace("New York", "NYC", columns=["city"])
        assert "NYC" in df["city"].values

    def test_no_match_replace(self, manipulator):
        """Test replacement with no matches."""
        df, count = manipulator.find_and_replace("NonExistent", "Something")
        assert count == 0


class TestFind:
    """Tests for find functionality."""

    def test_simple_find(self, manipulator):
        """Test simple find."""
        results = manipulator.find("Alice")
        assert len(results) == 1
        assert results.iloc[0]["name"] == "Alice"

    def test_regex_find(self, manipulator):
        """Test regex find."""
        results = manipulator.find(r"^[AB]", columns=["name"], regex=True)
        assert len(results) == 2  # Alice and Bob

    def test_case_insensitive_find(self, manipulator):
        """Test case-insensitive find."""
        results = manipulator.find("alice", case_sensitive=False)
        assert len(results) == 1


class TestColumnOperations:
    """Tests for column operations."""

    def test_add_column(self, manipulator):
        """Test adding a column."""
        df = manipulator.add_column("new_col", default_value="test")
        assert "new_col" in df.columns
        assert all(df["new_col"] == "test")

    def test_add_column_at_position(self, manipulator):
        """Test adding column at specific position."""
        df = manipulator.add_column("new_col", default_value=0, position=0)
        assert df.columns[0] == "new_col"

    def test_add_column_with_formula(self, manipulator):
        """Test adding column with formula."""
        df = manipulator.add_column(
            "age_doubled",
            formula=lambda df: df["age"] * 2
        )
        assert "age_doubled" in df.columns
        assert df["age_doubled"].iloc[0] == 50  # Alice's age doubled

    def test_remove_columns(self, manipulator):
        """Test removing columns."""
        df = manipulator.remove_columns(["email", "salary"])
        assert "email" not in df.columns
        assert "salary" not in df.columns
        assert "name" in df.columns

    def test_rename_columns(self, manipulator):
        """Test renaming columns."""
        df = manipulator.rename_columns({"name": "full_name", "age": "years"})
        assert "full_name" in df.columns
        assert "years" in df.columns
        assert "name" not in df.columns

    def test_reorder_columns(self, manipulator):
        """Test reordering columns."""
        new_order = ["age", "name", "city"]
        df = manipulator.reorder_columns(new_order)
        assert list(df.columns[:3]) == new_order

    def test_split_column(self, manipulator):
        """Test splitting a column."""
        # Add a column to split
        manipulator.add_column("full_email", default_value="user@domain.com")
        df = manipulator.split_column(
            "full_email", "@", ["user", "domain"]
        )
        assert "user" in df.columns
        assert "domain" in df.columns

    def test_merge_columns(self, manipulator):
        """Test merging columns."""
        df = manipulator.merge_columns(
            ["name", "city"],
            "name_city",
            delimiter=" - "
        )
        assert "name_city" in df.columns
        assert "Alice - New York" in df["name_city"].values


class TestRowFiltering:
    """Tests for row filtering."""

    def test_filter_equals(self, manipulator):
        """Test equality filter."""
        condition = FilterCondition("city", "eq", "New York")
        df = manipulator.filter_rows([condition])
        assert len(df) == 2
        assert all(df["city"] == "New York")

    def test_filter_greater_than(self, manipulator):
        """Test greater than filter."""
        condition = FilterCondition("age", "gt", 30)
        df = manipulator.filter_rows([condition])
        assert all(df["age"] > 30)

    def test_filter_contains(self, manipulator):
        """Test contains filter."""
        condition = FilterCondition("name", "contains", "li")
        df = manipulator.filter_rows([condition])
        assert len(df) == 2  # Alice and Charlie

    def test_filter_multiple_conditions_and(self, manipulator):
        """Test multiple conditions with AND."""
        conditions = [
            FilterCondition("age", "gt", 25),
            FilterCondition("salary", "ge", 60000),
        ]
        df = manipulator.filter_rows(conditions, logic="AND")
        assert all(df["age"] > 25)
        assert all(df["salary"] >= 60000)

    def test_filter_multiple_conditions_or(self, manipulator):
        """Test multiple conditions with OR."""
        conditions = [
            FilterCondition("city", "eq", "Boston"),
            FilterCondition("city", "eq", "Chicago"),
        ]
        df = manipulator.filter_rows(conditions, logic="OR")
        assert all(df["city"].isin(["Boston", "Chicago"]))

    def test_filter_isnull(self, manipulator):
        """Test null filter."""
        # Add some null values
        manipulator._df.loc[0, "salary"] = None
        condition = FilterCondition("salary", "isnull")
        df = manipulator.filter_rows([condition])
        assert len(df) == 1


class TestSorting:
    """Tests for sorting functionality."""

    def test_sort_ascending(self, manipulator):
        """Test ascending sort."""
        df = manipulator.sort(["age"], [SortOrder.ASCENDING])
        assert df["age"].iloc[0] == 25
        assert df["age"].iloc[-1] == 35

    def test_sort_descending(self, manipulator):
        """Test descending sort."""
        df = manipulator.sort(["salary"], [SortOrder.DESCENDING])
        assert df["salary"].iloc[0] == 75000

    def test_sort_multiple_columns(self, manipulator):
        """Test multi-column sort."""
        df = manipulator.sort(
            ["city", "age"],
            [SortOrder.ASCENDING, SortOrder.DESCENDING]
        )
        # Boston should come before Chicago
        cities = df["city"].unique()
        assert list(cities)[0] == "Boston" or list(cities)[0] == "Chicago"


class TestDuplicateHandling:
    """Tests for duplicate handling."""

    def test_find_duplicates(self, manipulator):
        """Test finding duplicates."""
        # Add duplicate city
        manipulator._df.loc[5] = ["Frank", 40, "New York", 80000, "frank@test.com"]
        duplicates = manipulator.find_duplicates(columns=["city"])
        assert len(duplicates) > 0

    def test_remove_duplicates(self, manipulator):
        """Test removing duplicates."""
        original_len = len(manipulator._df)
        # Add exact duplicate
        manipulator._df = pd.concat([manipulator._df, manipulator._df.iloc[[0]]], ignore_index=True)
        df, removed = manipulator.remove_duplicates()
        assert removed == 1
        assert len(df) == original_len


class TestDataCleaning:
    """Tests for data cleaning."""

    def test_clean_whitespace(self, manipulator):
        """Test whitespace cleaning."""
        manipulator._df.loc[0, "name"] = "  Alice  "
        df = manipulator.clean_whitespace(columns=["name"])
        assert df.loc[0, "name"] == "Alice"

    def test_fill_missing_value(self, manipulator):
        """Test filling missing values with a value."""
        manipulator._df.loc[0, "salary"] = None
        df = manipulator.fill_missing(columns=["salary"], method="value", value=0)
        assert df.loc[0, "salary"] == 0

    def test_fill_missing_mean(self, manipulator):
        """Test filling missing values with mean."""
        original_mean = manipulator._df["salary"].mean()
        manipulator._df.loc[0, "salary"] = None
        df = manipulator.fill_missing(columns=["salary"], method="mean")
        assert pd.notna(df.loc[0, "salary"])

    def test_convert_types(self, manipulator):
        """Test type conversion."""
        df = manipulator.convert_types({"age": "float"})
        assert df["age"].dtype == float


class TestStatistics:
    """Tests for statistics."""

    def test_get_statistics(self, manipulator):
        """Test getting statistics."""
        stats = manipulator.get_statistics()
        assert stats["row_count"] == 5
        assert stats["column_count"] == 5
        assert "name" in stats["columns"]
        assert "salary" in stats["missing_values"]
