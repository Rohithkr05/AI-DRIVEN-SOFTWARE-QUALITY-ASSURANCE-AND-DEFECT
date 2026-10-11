"""
============================================================
BASE LANGUAGE ANALYZER INTERFACE
============================================================
Defines the contract for language-aware static and structural
analyzers in CodeGuard AI.
============================================================
"""

from typing import Any, Dict, List, Optional


class RecommendationFinding:
    """Represents an actionable, beginner-friendly quality recommendation."""

    def __init__(
        self,
        title: str,
        problem: str,
        why_it_matters: str,
        what_to_do: str,
        expected_benefit: str,
        how_to_verify: str,
        severity: str,
        priority: str,
        source: str = "RULE_BASED",
        language: str = "General",
        location: str = "File-level",
        detected_issue: str = "",
        metric_values: Optional[Dict[str, Any]] = None,
        rule: str = "",
        static_analysis: str = "",
        refactoring_hint: str = "",
    ):
        self.title = title
        self.problem = problem
        self.why_it_matters = why_it_matters
        self.what_to_do = what_to_do
        self.expected_benefit = expected_benefit
        self.how_to_verify = how_to_verify
        self.severity = severity
        self.priority = priority
        self.source = source
        self.language = language
        self.location = location
        self.detected_issue = detected_issue or problem
        self.metric_values = metric_values or {}
        self.rule = rule
        self.static_analysis = static_analysis
        self.refactoring_hint = refactoring_hint

    def to_dict(self) -> Dict[str, Any]:
        """Convert finding into dictionary format compatible with CodeGuard AI schema."""
        return {
            "title": self.title,
            "problem": self.problem,
            "why_it_matters": self.why_it_matters,
            "what_to_do": self.what_to_do,
            "expected_benefit": self.expected_benefit,
            "how_to_verify": self.how_to_verify,
            "severity": self.severity,
            "priority": self.priority,
            "source_of_recommendation": self.source,
            "description": f"{self.problem} {self.why_it_matters}",
            "detected_issue": self.detected_issue,
            "suggested_action": self.what_to_do,
            "verification_method": self.how_to_verify,
            "evidence": {
                "problem": self.problem,
                "why_it_matters": self.why_it_matters,
                "what_to_do": self.what_to_do,
                "expected_benefit": self.expected_benefit,
                "how_to_verify": self.how_to_verify,
                "refactoring_hint": self.refactoring_hint,
                "technical_details": {
                    "language": self.language,
                    "location": self.location,
                    "detected_issue": self.detected_issue,
                    "metric_values": self.metric_values,
                    "rule": self.rule,
                    "static_analysis": self.static_analysis,
                },
                **self.metric_values,
            },
        }


class BaseLanguageAnalyzer:
    """Base class for language-specific analyzers."""

    language_name = "General"

    def can_analyze(self, language: str, filename: str) -> bool:
        """Return True if this analyzer handles the given language or filename."""
        raise NotImplementedError

    def analyze(
        self,
        source_code: str,
        metrics: Dict[str, Any],
        filename: str = "",
        ai_data: Optional[Dict[str, Any]] = None,
        hybrid_data: Optional[Dict[str, Any]] = None,
    ) -> List[RecommendationFinding]:
        """
        Inspect the actual source code and metrics to generate
        language-aware findings.
        """
        raise NotImplementedError
