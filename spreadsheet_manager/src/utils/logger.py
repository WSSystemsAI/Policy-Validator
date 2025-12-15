"""Logging configuration and utilities."""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional


def setup_logging(
    level: int = logging.INFO,
    log_file: Optional[str] = None,
    log_format: Optional[str] = None,
    console_output: bool = True,
) -> logging.Logger:
    """
    Configure logging for the application.

    Args:
        level: Logging level.
        log_file: Optional file path for logging.
        log_format: Custom log format string.
        console_output: Whether to output to console.

    Returns:
        Configured root logger.
    """
    if log_format is None:
        log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # Get root logger
    logger = logging.getLogger("spreadsheet_manager")
    logger.setLevel(level)

    # Clear existing handlers
    logger.handlers.clear()

    formatter = logging.Formatter(log_format)

    # Console handler
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    # File handler
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger with the given name.

    Args:
        name: Logger name (usually module name).

    Returns:
        Logger instance.
    """
    return logging.getLogger(f"spreadsheet_manager.{name}")


class OperationLogger:
    """
    Logger for tracking operations with timing and details.

    Useful for tracking long-running operations and generating reports.
    """

    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize operation logger.

        Args:
            logger: Logger instance to use.
        """
        self._logger = logger or get_logger("operations")
        self._operations: list = []
        self._current_operation: Optional[dict] = None

    def start_operation(self, name: str, details: Optional[dict] = None) -> None:
        """
        Start logging an operation.

        Args:
            name: Operation name.
            details: Additional details.
        """
        self._current_operation = {
            "name": name,
            "start_time": datetime.now(),
            "details": details or {},
            "status": "in_progress",
            "messages": [],
        }
        self._logger.info(f"Starting operation: {name}")

    def log_message(self, message: str, level: int = logging.INFO) -> None:
        """
        Log a message during an operation.

        Args:
            message: Log message.
            level: Logging level.
        """
        if self._current_operation:
            self._current_operation["messages"].append({
                "time": datetime.now(),
                "message": message,
                "level": level,
            })
        self._logger.log(level, message)

    def end_operation(self, success: bool = True, result: Optional[dict] = None) -> dict:
        """
        End the current operation.

        Args:
            success: Whether operation succeeded.
            result: Operation result details.

        Returns:
            Operation summary.
        """
        if not self._current_operation:
            return {}

        self._current_operation["end_time"] = datetime.now()
        self._current_operation["duration"] = (
            self._current_operation["end_time"] - self._current_operation["start_time"]
        ).total_seconds()
        self._current_operation["status"] = "success" if success else "failed"
        self._current_operation["result"] = result or {}

        self._operations.append(self._current_operation)

        status_msg = "completed successfully" if success else "failed"
        self._logger.info(
            f"Operation '{self._current_operation['name']}' {status_msg} "
            f"in {self._current_operation['duration']:.2f}s"
        )

        op = self._current_operation
        self._current_operation = None
        return op

    def get_operations_summary(self) -> dict:
        """
        Get summary of all logged operations.

        Returns:
            Operations summary.
        """
        if not self._operations:
            return {"total": 0, "successful": 0, "failed": 0, "operations": []}

        successful = sum(1 for op in self._operations if op["status"] == "success")
        total_duration = sum(op.get("duration", 0) for op in self._operations)

        return {
            "total": len(self._operations),
            "successful": successful,
            "failed": len(self._operations) - successful,
            "total_duration_seconds": total_duration,
            "operations": [
                {
                    "name": op["name"],
                    "status": op["status"],
                    "duration": op.get("duration", 0),
                    "start_time": op["start_time"].isoformat(),
                }
                for op in self._operations
            ],
        }

    def clear(self) -> None:
        """Clear operation history."""
        self._operations.clear()
        self._current_operation = None
