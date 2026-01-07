"""
Allow running as: python -m policy_validator
"""
from .cli import main
import sys

if __name__ == "__main__":
    sys.exit(main())
