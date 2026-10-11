"""
CodeGuard AI - Verification Package
Provides re-analysis, multi-language syntax verification, and before-and-after comparison
for refactored source code candidates.
"""

from src.verification.verification_service import (
    verify_refactoring,
    run_syntax_compilation_check,
    reanalyze_code,
)

__all__ = [
    "verify_refactoring",
    "run_syntax_compilation_check",
    "reanalyze_code",
]
