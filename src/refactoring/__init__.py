"""
CodeGuard AI - Refactoring Module
Provides Groq-powered AI source code refactoring and local fallback capabilities.
"""

from src.refactoring.llm_service import (
    refactor_code,
    rule_based_fallback,
    call_groq_api,
    get_groq_config,
)

__all__ = [
    "refactor_code",
    "rule_based_fallback",
    "call_groq_api",
    "get_groq_config",
]
