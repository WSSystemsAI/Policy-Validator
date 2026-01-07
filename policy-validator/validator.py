#!/usr/bin/env python3
"""
Policy-as-Code Validator - Main Entry Point

Formal verification tool for access control policies using Z3 SMT solver.

Usage:
    python validator.py validate policy.yaml
    python validator.py compare policy1.yaml policy2.yaml
    python validator.py info policy.yaml
"""

import sys
from pathlib import Path

# Add src to path for direct execution
src_path = Path(__file__).parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from src.cli import main

if __name__ == "__main__":
    sys.exit(main())
