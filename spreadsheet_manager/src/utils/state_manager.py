"""State management with undo/redo functionality."""

from typing import Any, Dict, List, Optional, Callable
import pandas as pd
import copy
import logging
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class StateSnapshot:
    """Snapshot of application state."""
    data: Dict[str, pd.DataFrame]
    timestamp: datetime
    description: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        # Deep copy DataFrames to prevent reference issues
        self.data = {k: v.copy() for k, v in self.data.items()}


class UndoRedoManager:
    """
    Manages undo/redo history for DataFrame operations.

    Maintains a stack of state snapshots for reverting changes.
    """

    def __init__(self, max_history: int = 50):
        """
        Initialize undo/redo manager.

        Args:
            max_history: Maximum number of states to keep in history.
        """
        self._undo_stack: List[StateSnapshot] = []
        self._redo_stack: List[StateSnapshot] = []
        self._max_history = max_history
        self._current_state: Optional[StateSnapshot] = None

    def save_state(
        self,
        data: Dict[str, pd.DataFrame],
        description: str = "State change",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Save current state for potential undo.

        Args:
            data: Current DataFrame data.
            description: Description of the change.
            metadata: Additional metadata.
        """
        if self._current_state is not None:
            self._undo_stack.append(self._current_state)

            # Trim history if needed
            while len(self._undo_stack) > self._max_history:
                self._undo_stack.pop(0)

        # Clear redo stack when new state is saved
        self._redo_stack.clear()

        self._current_state = StateSnapshot(
            data=data,
            timestamp=datetime.now(),
            description=description,
            metadata=metadata or {},
        )

        logger.debug(f"Saved state: {description}")

    def undo(self) -> Optional[StateSnapshot]:
        """
        Undo to previous state.

        Returns:
            Previous state snapshot or None if no history.
        """
        if not self._undo_stack:
            logger.warning("No more states to undo")
            return None

        # Save current state to redo stack
        if self._current_state is not None:
            self._redo_stack.append(self._current_state)

        # Pop previous state
        self._current_state = self._undo_stack.pop()
        logger.info(f"Undid to: {self._current_state.description}")

        return self._current_state

    def redo(self) -> Optional[StateSnapshot]:
        """
        Redo to next state.

        Returns:
            Next state snapshot or None if no redo available.
        """
        if not self._redo_stack:
            logger.warning("No more states to redo")
            return None

        # Save current state to undo stack
        if self._current_state is not None:
            self._undo_stack.append(self._current_state)

        # Pop next state
        self._current_state = self._redo_stack.pop()
        logger.info(f"Redid to: {self._current_state.description}")

        return self._current_state

    def get_current_state(self) -> Optional[StateSnapshot]:
        """Get current state."""
        return self._current_state

    def can_undo(self) -> bool:
        """Check if undo is available."""
        return len(self._undo_stack) > 0

    def can_redo(self) -> bool:
        """Check if redo is available."""
        return len(self._redo_stack) > 0

    def get_history(self) -> List[Dict[str, Any]]:
        """
        Get undo history.

        Returns:
            List of history entries.
        """
        history = []

        for i, state in enumerate(self._undo_stack):
            history.append({
                "index": i,
                "description": state.description,
                "timestamp": state.timestamp.isoformat(),
                "sheets": list(state.data.keys()),
            })

        return history

    def clear_history(self) -> None:
        """Clear all history."""
        self._undo_stack.clear()
        self._redo_stack.clear()
        logger.info("Cleared undo/redo history")

    @property
    def undo_count(self) -> int:
        """Get number of undo steps available."""
        return len(self._undo_stack)

    @property
    def redo_count(self) -> int:
        """Get number of redo steps available."""
        return len(self._redo_stack)


class StateManager:
    """
    Comprehensive state manager for the spreadsheet application.

    Manages current data, undo/redo, and change tracking.
    """

    def __init__(self, max_history: int = 50):
        """
        Initialize state manager.

        Args:
            max_history: Maximum undo history size.
        """
        self._data: Dict[str, pd.DataFrame] = {}
        self._metadata: Dict[str, Dict[str, Any]] = {}
        self._undo_manager = UndoRedoManager(max_history)
        self._change_callbacks: List[Callable[[str, Dict], None]] = []
        self._is_modified: bool = False
        self._source_path: Optional[str] = None

    @property
    def data(self) -> Dict[str, pd.DataFrame]:
        """Get all data."""
        return self._data

    @property
    def is_modified(self) -> bool:
        """Check if data has been modified."""
        return self._is_modified

    @property
    def source_path(self) -> Optional[str]:
        """Get source file path."""
        return self._source_path

    def load_data(
        self,
        data: Dict[str, pd.DataFrame],
        source_path: Optional[str] = None,
        clear_history: bool = True,
    ) -> None:
        """
        Load data into state manager.

        Args:
            data: Dictionary of sheet name -> DataFrame.
            source_path: Source file path.
            clear_history: Whether to clear undo history.
        """
        self._data = {k: v.copy() for k, v in data.items()}
        self._source_path = source_path
        self._is_modified = False

        if clear_history:
            self._undo_manager.clear_history()

        self._undo_manager.save_state(self._data, "Initial load")
        self._notify_change("load", {"sheets": list(data.keys())})

        logger.info(f"Loaded {len(data)} sheets into state manager")

    def get_sheet(self, sheet_name: str) -> Optional[pd.DataFrame]:
        """Get a specific sheet's DataFrame."""
        return self._data.get(sheet_name)

    def set_sheet(
        self,
        sheet_name: str,
        df: pd.DataFrame,
        description: str = "Update sheet",
    ) -> None:
        """
        Set/update a sheet's data.

        Args:
            sheet_name: Name of the sheet.
            df: DataFrame to set.
            description: Description for undo history.
        """
        self._undo_manager.save_state(self._data, description)
        self._data[sheet_name] = df.copy()
        self._is_modified = True
        self._notify_change("update", {"sheet": sheet_name})

    def add_sheet(
        self,
        sheet_name: str,
        df: Optional[pd.DataFrame] = None,
    ) -> None:
        """
        Add a new sheet.

        Args:
            sheet_name: Name for new sheet.
            df: Optional initial DataFrame.
        """
        if sheet_name in self._data:
            raise ValueError(f"Sheet '{sheet_name}' already exists")

        self._undo_manager.save_state(self._data, f"Add sheet '{sheet_name}'")
        self._data[sheet_name] = df.copy() if df is not None else pd.DataFrame()
        self._is_modified = True
        self._notify_change("add_sheet", {"sheet": sheet_name})

    def remove_sheet(self, sheet_name: str) -> None:
        """Remove a sheet."""
        if sheet_name not in self._data:
            raise ValueError(f"Sheet '{sheet_name}' not found")

        self._undo_manager.save_state(self._data, f"Remove sheet '{sheet_name}'")
        del self._data[sheet_name]
        self._is_modified = True
        self._notify_change("remove_sheet", {"sheet": sheet_name})

    def rename_sheet(self, old_name: str, new_name: str) -> None:
        """Rename a sheet."""
        if old_name not in self._data:
            raise ValueError(f"Sheet '{old_name}' not found")
        if new_name in self._data:
            raise ValueError(f"Sheet '{new_name}' already exists")

        self._undo_manager.save_state(self._data, f"Rename sheet '{old_name}' to '{new_name}'")
        self._data[new_name] = self._data.pop(old_name)
        self._is_modified = True
        self._notify_change("rename_sheet", {"old_name": old_name, "new_name": new_name})

    def get_sheet_names(self) -> List[str]:
        """Get list of sheet names."""
        return list(self._data.keys())

    def undo(self) -> bool:
        """
        Undo last change.

        Returns:
            True if undo was successful.
        """
        state = self._undo_manager.undo()
        if state:
            self._data = {k: v.copy() for k, v in state.data.items()}
            self._is_modified = True
            self._notify_change("undo", {"description": state.description})
            return True
        return False

    def redo(self) -> bool:
        """
        Redo last undone change.

        Returns:
            True if redo was successful.
        """
        state = self._undo_manager.redo()
        if state:
            self._data = {k: v.copy() for k, v in state.data.items()}
            self._is_modified = True
            self._notify_change("redo", {"description": state.description})
            return True
        return False

    def can_undo(self) -> bool:
        """Check if undo is available."""
        return self._undo_manager.can_undo()

    def can_redo(self) -> bool:
        """Check if redo is available."""
        return self._undo_manager.can_redo()

    def get_history(self) -> List[Dict[str, Any]]:
        """Get undo history."""
        return self._undo_manager.get_history()

    def mark_saved(self) -> None:
        """Mark current state as saved."""
        self._is_modified = False

    def add_change_callback(self, callback: Callable[[str, Dict], None]) -> None:
        """Add callback for state changes."""
        self._change_callbacks.append(callback)

    def _notify_change(self, change_type: str, details: Dict[str, Any]) -> None:
        """Notify callbacks of state change."""
        for callback in self._change_callbacks:
            try:
                callback(change_type, details)
            except Exception as e:
                logger.error(f"Error in change callback: {e}")

    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about current state."""
        stats = {
            "sheet_count": len(self._data),
            "sheets": {},
            "total_rows": 0,
            "total_columns": 0,
            "is_modified": self._is_modified,
            "undo_available": self._undo_manager.undo_count,
            "redo_available": self._undo_manager.redo_count,
        }

        for name, df in self._data.items():
            sheet_stats = {
                "rows": len(df),
                "columns": len(df.columns),
                "column_names": df.columns.tolist(),
                "memory_mb": df.memory_usage(deep=True).sum() / (1024 * 1024),
            }
            stats["sheets"][name] = sheet_stats
            stats["total_rows"] += len(df)
            stats["total_columns"] += len(df.columns)

        return stats
