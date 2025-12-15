"""Tests for StateManager and UndoRedoManager."""

import pytest
import pandas as pd

from src.utils.state_manager import StateManager, UndoRedoManager, StateSnapshot


@pytest.fixture
def sample_data():
    """Create sample data for testing."""
    return {
        "Sheet1": pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]}),
        "Sheet2": pd.DataFrame({"x": ["a", "b", "c"], "y": ["d", "e", "f"]}),
    }


class TestUndoRedoManager:
    """Tests for UndoRedoManager."""

    def test_save_state(self):
        """Test saving state."""
        manager = UndoRedoManager()
        data = {"Sheet1": pd.DataFrame({"a": [1, 2, 3]})}

        manager.save_state(data, "Initial")
        assert manager.get_current_state() is not None
        assert manager.get_current_state().description == "Initial"

    def test_undo(self):
        """Test undo operation."""
        manager = UndoRedoManager()
        data1 = {"Sheet1": pd.DataFrame({"a": [1, 2, 3]})}
        data2 = {"Sheet1": pd.DataFrame({"a": [4, 5, 6]})}

        manager.save_state(data1, "State 1")
        manager.save_state(data2, "State 2")

        assert manager.can_undo() is True
        state = manager.undo()
        assert state.description == "State 1"

    def test_redo(self):
        """Test redo operation."""
        manager = UndoRedoManager()
        data1 = {"Sheet1": pd.DataFrame({"a": [1, 2, 3]})}
        data2 = {"Sheet1": pd.DataFrame({"a": [4, 5, 6]})}

        manager.save_state(data1, "State 1")
        manager.save_state(data2, "State 2")
        manager.undo()

        assert manager.can_redo() is True
        state = manager.redo()
        assert state.description == "State 2"

    def test_undo_clears_redo_on_new_save(self):
        """Test that redo stack is cleared on new save."""
        manager = UndoRedoManager()
        data1 = {"Sheet1": pd.DataFrame({"a": [1]})}
        data2 = {"Sheet1": pd.DataFrame({"a": [2]})}
        data3 = {"Sheet1": pd.DataFrame({"a": [3]})}

        manager.save_state(data1, "State 1")
        manager.save_state(data2, "State 2")
        manager.undo()

        assert manager.can_redo() is True

        manager.save_state(data3, "State 3")
        assert manager.can_redo() is False

    def test_max_history(self):
        """Test maximum history limit."""
        manager = UndoRedoManager(max_history=3)

        for i in range(5):
            data = {"Sheet1": pd.DataFrame({"a": [i]})}
            manager.save_state(data, f"State {i}")

        assert manager.undo_count <= 3

    def test_cannot_undo_empty(self):
        """Test undo with no history."""
        manager = UndoRedoManager()
        assert manager.can_undo() is False
        assert manager.undo() is None

    def test_cannot_redo_empty(self):
        """Test redo with no redo stack."""
        manager = UndoRedoManager()
        manager.save_state({"Sheet1": pd.DataFrame()}, "Initial")
        assert manager.can_redo() is False
        assert manager.redo() is None

    def test_get_history(self):
        """Test getting history."""
        manager = UndoRedoManager()
        data1 = {"Sheet1": pd.DataFrame({"a": [1]})}
        data2 = {"Sheet1": pd.DataFrame({"a": [2]})}

        manager.save_state(data1, "First")
        manager.save_state(data2, "Second")

        history = manager.get_history()
        assert len(history) == 1  # Only undo stack, not current
        assert history[0]["description"] == "First"

    def test_clear_history(self):
        """Test clearing history."""
        manager = UndoRedoManager()
        manager.save_state({"Sheet1": pd.DataFrame()}, "State 1")
        manager.save_state({"Sheet1": pd.DataFrame()}, "State 2")

        manager.clear_history()
        assert manager.undo_count == 0
        assert manager.redo_count == 0


class TestStateManager:
    """Tests for StateManager."""

    def test_load_data(self, sample_data):
        """Test loading data."""
        manager = StateManager()
        manager.load_data(sample_data, source_path="/test/path.xlsx")

        assert manager.get_sheet_names() == ["Sheet1", "Sheet2"]
        assert manager.source_path == "/test/path.xlsx"
        assert manager.is_modified is False

    def test_get_sheet(self, sample_data):
        """Test getting a sheet."""
        manager = StateManager()
        manager.load_data(sample_data)

        df = manager.get_sheet("Sheet1")
        assert df is not None
        assert len(df) == 3

    def test_set_sheet(self, sample_data):
        """Test setting a sheet."""
        manager = StateManager()
        manager.load_data(sample_data)

        new_df = pd.DataFrame({"c": [7, 8, 9]})
        manager.set_sheet("Sheet1", new_df, "Updated Sheet1")

        df = manager.get_sheet("Sheet1")
        assert "c" in df.columns
        assert manager.is_modified is True
        assert manager.can_undo() is True

    def test_add_sheet(self, sample_data):
        """Test adding a sheet."""
        manager = StateManager()
        manager.load_data(sample_data)

        manager.add_sheet("NewSheet", pd.DataFrame({"new": [1, 2]}))

        assert "NewSheet" in manager.get_sheet_names()
        assert manager.is_modified is True

    def test_add_sheet_duplicate_error(self, sample_data):
        """Test adding duplicate sheet raises error."""
        manager = StateManager()
        manager.load_data(sample_data)

        with pytest.raises(ValueError):
            manager.add_sheet("Sheet1")

    def test_remove_sheet(self, sample_data):
        """Test removing a sheet."""
        manager = StateManager()
        manager.load_data(sample_data)

        manager.remove_sheet("Sheet2")
        assert "Sheet2" not in manager.get_sheet_names()
        assert manager.can_undo() is True

    def test_remove_nonexistent_sheet_error(self, sample_data):
        """Test removing nonexistent sheet raises error."""
        manager = StateManager()
        manager.load_data(sample_data)

        with pytest.raises(ValueError):
            manager.remove_sheet("NonExistent")

    def test_rename_sheet(self, sample_data):
        """Test renaming a sheet."""
        manager = StateManager()
        manager.load_data(sample_data)

        manager.rename_sheet("Sheet1", "RenamedSheet")
        assert "RenamedSheet" in manager.get_sheet_names()
        assert "Sheet1" not in manager.get_sheet_names()

    def test_rename_to_existing_error(self, sample_data):
        """Test renaming to existing name raises error."""
        manager = StateManager()
        manager.load_data(sample_data)

        with pytest.raises(ValueError):
            manager.rename_sheet("Sheet1", "Sheet2")

    def test_undo_redo(self, sample_data):
        """Test undo and redo operations."""
        manager = StateManager()
        manager.load_data(sample_data)

        original_df = manager.get_sheet("Sheet1").copy()
        manager.set_sheet("Sheet1", pd.DataFrame({"new": [1]}), "Modify")

        # Undo
        assert manager.undo() is True
        assert manager.get_sheet("Sheet1").equals(original_df)

        # Redo
        assert manager.redo() is True
        assert "new" in manager.get_sheet("Sheet1").columns

    def test_mark_saved(self, sample_data):
        """Test marking as saved."""
        manager = StateManager()
        manager.load_data(sample_data)
        manager.set_sheet("Sheet1", pd.DataFrame({"c": [1]}), "Modify")

        assert manager.is_modified is True
        manager.mark_saved()
        assert manager.is_modified is False

    def test_change_callbacks(self, sample_data):
        """Test change callbacks."""
        manager = StateManager()
        callback_data = {"called": False, "type": None}

        def callback(change_type, details):
            callback_data["called"] = True
            callback_data["type"] = change_type

        manager.add_change_callback(callback)
        manager.load_data(sample_data)

        assert callback_data["called"] is True
        assert callback_data["type"] == "load"

    def test_get_statistics(self, sample_data):
        """Test getting statistics."""
        manager = StateManager()
        manager.load_data(sample_data)

        stats = manager.get_statistics()

        assert stats["sheet_count"] == 2
        assert "Sheet1" in stats["sheets"]
        assert stats["sheets"]["Sheet1"]["rows"] == 3
        assert stats["sheets"]["Sheet1"]["columns"] == 2


class TestStateSnapshot:
    """Tests for StateSnapshot class."""

    def test_snapshot_copies_data(self):
        """Test that snapshot deep copies data."""
        original_df = pd.DataFrame({"a": [1, 2, 3]})
        data = {"Sheet1": original_df}

        from datetime import datetime
        snapshot = StateSnapshot(
            data=data,
            timestamp=datetime.now(),
            description="Test"
        )

        # Modify original
        original_df.loc[0, "a"] = 999

        # Snapshot should be unchanged
        assert snapshot.data["Sheet1"].loc[0, "a"] == 1
