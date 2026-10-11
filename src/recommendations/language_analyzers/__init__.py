"""
============================================================
CODEGUARD AI - LANGUAGE ANALYZER REGISTRY
============================================================
Dispatches source code to the appropriate language-aware analyzer:
- Python (.py)
- Java (.java)
- C (.c, .h)
- C++ (.cpp, .cc, .cxx, .hpp)
- JavaScript (.js, .jsx, .mjs, .cjs, .ts, .tsx)
- HTML (.html, .htm)
- CSS (.css)
- Generic (fallback)
============================================================
"""

from typing import List
from src.recommendations.language_analyzers.base_analyzer import (
    BaseLanguageAnalyzer,
    RecommendationFinding,
)
from src.recommendations.language_analyzers.python_analyzer import PythonAnalyzer
from src.recommendations.language_analyzers.java_analyzer import JavaAnalyzer
from src.recommendations.language_analyzers.c_analyzer import CAnalyzer
from src.recommendations.language_analyzers.cpp_analyzer import CppAnalyzer
from src.recommendations.language_analyzers.javascript_analyzer import JavaScriptAnalyzer
from src.recommendations.language_analyzers.html_analyzer import HtmlAnalyzer
from src.recommendations.language_analyzers.css_analyzer import CssAnalyzer
from src.recommendations.language_analyzers.generic_analyzer import GenericAnalyzer

_ANALYZERS: List[BaseLanguageAnalyzer] = [
    PythonAnalyzer(),
    JavaAnalyzer(),
    CAnalyzer(),
    CppAnalyzer(),
    JavaScriptAnalyzer(),
    HtmlAnalyzer(),
    CssAnalyzer(),
]

_GENERIC_ANALYZER = GenericAnalyzer()
GenericMetricAnalyzer = GenericAnalyzer


def get_language_analyzer(language: str = "", filename: str = "") -> BaseLanguageAnalyzer:
    """
    Select the most suitable language analyzer based on language name
    or file extension. Falls back to GenericAnalyzer.
    """
    for analyzer in _ANALYZERS:
        if analyzer.can_analyze(language, filename):
            return analyzer
    return _GENERIC_ANALYZER


def get_supported_languages() -> List[str]:
    """Return list of distinct supported language names."""
    return ["Python", "Java", "C", "C++", "JavaScript", "HTML", "CSS"]


__all__ = [
    "BaseLanguageAnalyzer",
    "RecommendationFinding",
    "PythonAnalyzer",
    "JavaAnalyzer",
    "CAnalyzer",
    "CppAnalyzer",
    "JavaScriptAnalyzer",
    "HtmlAnalyzer",
    "CssAnalyzer",
    "GenericAnalyzer",
    "GenericMetricAnalyzer",
    "get_language_analyzer",
    "get_supported_languages",
]
