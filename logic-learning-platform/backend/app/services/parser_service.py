"""
Centralized Parser Service

Provides singleton instances of TFL and FOL parsers to avoid duplication
and improve performance across the application.
"""

from .parser.fol_parser import FOLParser
from .parser.tfl_parser import TFLParser

# Module-level singleton instances
_tfl_parser = None
_fol_parser = None


def get_tfl_parser() -> TFLParser:
    """Get the singleton TFL parser instance."""
    global _tfl_parser
    if _tfl_parser is None:
        _tfl_parser = TFLParser()
    return _tfl_parser


def get_fol_parser() -> FOLParser:
    """Get the singleton FOL parser instance."""
    global _fol_parser
    if _fol_parser is None:
        _fol_parser = FOLParser()
    return _fol_parser


def get_parser(logic_type: str):
    """
    Get the appropriate parser for the given logic type.

    Args:
        logic_type: "TFL" or "FOL"

    Returns:
        TFLParser or FOLParser instance

    Raises:
        ValueError: If logic_type is not supported
    """
    logic_type_upper = logic_type.upper()
    if logic_type_upper == "TFL":
        return get_tfl_parser()
    elif logic_type_upper == "FOL":
        return get_fol_parser()
    else:
        raise ValueError(f"Unsupported logic type: {logic_type}")
