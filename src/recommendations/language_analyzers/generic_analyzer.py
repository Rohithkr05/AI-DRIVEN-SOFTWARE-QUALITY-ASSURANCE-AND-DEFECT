"""
============================================================
GENERIC LANGUAGE ANALYZER
============================================================
Fallback analyzer for general source files or languages without
a dedicated AST parser. Evaluates structural metrics (CC, LOC,
Halstead volume, and documentation).
============================================================
"""

from typing import Any, Dict, List, Optional
from src.recommendations.language_analyzers.base_analyzer import (
    BaseLanguageAnalyzer,
    RecommendationFinding,
)


class GenericAnalyzer(BaseLanguageAnalyzer):
    language_name = "General"

    def can_analyze(self, language: str, filename: str) -> bool:
        return True  # Fallback for all

    def analyze(
        self,
        source_code: str,
        metrics: Dict[str, Any],
        filename: str = "",
        ai_data: Optional[Dict[str, Any]] = None,
        hybrid_data: Optional[Dict[str, Any]] = None,
    ) -> List[RecommendationFinding]:
        findings: List[RecommendationFinding] = []

        cc = float(metrics.get("cyclomatic_complexity", metrics.get("v(g)", 0)) or 0)
        branches = float(metrics.get("branch_count", metrics.get("branchCount", 0)) or 0)
        loc = float(metrics.get("loc", 0) or 0)
        volume = float(metrics.get("halstead_volume", metrics.get("v", 0)) or 0)
        comments = float(metrics.get("comments", metrics.get("lOComment", 0)) or 0)

        # 1. High Complexity
        if cc >= 10:
            is_severe = branches >= 8
            findings.append(
                RecommendationFinding(
                    title="Some parts of your code are too complicated.",
                    problem=f"Your code has many different paths it can follow ({cc:.0f} paths) and makes {branches:.0f} decisions through its conditions.",
                    why_it_matters="When code has too many paths and conditions, it becomes harder to understand, test, and update without breaking things.",
                    what_to_do="Simplify the many choices your code makes, return early when checks fail, and split big blocks into smaller helper functions.",
                    expected_benefit="Makes your code much easier to read, test, and maintain.",
                    how_to_verify="Check your code again and verify that the number of paths decreases to 7 or fewer.",
                    severity="CRITICAL" if is_severe else "HIGH",
                    priority="CRITICAL" if is_severe else "HIGH",
                    language=self.language_name,
                    location="File-level",
                    detected_issue=f"Your code has {cc:.0f} different execution paths (recommended: 10 or fewer)",
                    metric_values={"cyclomatic_complexity": cc, "branch_count": branches},
                    rule="Structural Complexity Limit (Paths <= 10)",
                    static_analysis=f"Paths={cc:.0f}, Decisions={branches:.0f}",
                    refactoring_hint=(
                        "// Strategy / Dispatch pattern preview:\n"
                        "// Replace multiple if/else branches with a lookup map or helper functions."
                    ),
                )
            )
        elif 7 <= cc < 10:
            findings.append(
                RecommendationFinding(
                    title="Make complicated code easier to understand.",
                    problem=f"Your code has {cc:.0f} different paths and is starting to get complicated.",
                    why_it_matters="As code grows more complex, it takes longer to understand and errors can easily sneak in.",
                    what_to_do="Simplify the choices your code makes by moving secondary checks into smaller helper functions.",
                    expected_benefit="Keeps your program simple before it becomes difficult to manage.",
                    how_to_verify="Check that your code paths stay at 6 or fewer.",
                    severity="MEDIUM",
                    priority="MEDIUM",
                    language=self.language_name,
                    location="File-level",
                    detected_issue=f"Your code has {cc:.0f} execution paths (recommended: 7 or fewer)",
                    metric_values={"cyclomatic_complexity": cc, "branch_count": branches},
                    rule="Moderate Complexity Limit (7 <= Paths < 10)",
                    static_analysis=f"Extracted paths={cc:.0f}",
                    refactoring_hint="// Consider using early returns or consolidating conditions.",
                )
            )

        # 2. Monolithic File Size
        if loc >= 200:
            findings.append(
                RecommendationFinding(
                    title="This file has grown too large.",
                    problem=f"This file contains {loc:.0f} lines of code, doing many different jobs at once.",
                    why_it_matters="Very long files are difficult to read through and make it hard to find what you are looking for.",
                    what_to_do="Split the file into a few smaller files, grouping related functions together.",
                    expected_benefit="Keeps each file short, focused, and easy to find things in.",
                    how_to_verify="Make sure each new file stays under 150 lines of code.",
                    severity="HIGH",
                    priority="HIGH",
                    language=self.language_name,
                    location="File-level",
                    detected_issue=f"File length is {loc:.0f} lines of code (recommended: 200 or fewer)",
                    metric_values={"loc": loc},
                    rule="File Length Guideline (LOC <= 200)",
                    static_analysis=f"LOC count: {loc:.0f}",
                    refactoring_hint="// Separate types, business logic, and utility functions into dedicated modules.",
                )
            )
        elif 100 <= loc < 200:
            findings.append(
                RecommendationFinding(
                    title="This file is starting to get crowded.",
                    problem=f"This file has {loc:.0f} lines of code and is beginning to handle multiple tasks.",
                    why_it_matters="Splitting tasks early keeps your project neat as you add more features.",
                    what_to_do="Move helper functions into their own separate files.",
                    expected_benefit="Prevents the file from becoming overwhelmingly long.",
                    how_to_verify="Check that the file size stabilizes around 100 lines.",
                    severity="MEDIUM",
                    priority="MEDIUM",
                    language=self.language_name,
                    location="File-level",
                    detected_issue=f"File length is {loc:.0f} lines",
                    metric_values={"loc": loc},
                    rule="Growing File Guideline (100 <= LOC < 200)",
                    static_analysis=f"LOC count: {loc:.0f}",
                    refactoring_hint="// Extract helpers into dedicated support files.",
                )
            )

        # 3. Excessive Halstead Volume
        if volume >= 1000:
            findings.append(
                RecommendationFinding(
                    title="Your code contains a lot of complex operations.",
                    problem=f"This code performs a large number of calculations, variables, and operations (total complexity: {volume:.0f}).",
                    why_it_matters="Packed calculations and complex expressions are tiring to read and easy to misinterpret.",
                    what_to_do="Break long expressions into smaller steps and save intermediate values in clearly named variables.",
                    expected_benefit="Makes your calculations self-explanatory and easy to follow.",
                    how_to_verify="Re-run analysis to confirm your operations are simpler and more readable.",
                    severity="HIGH",
                    priority="HIGH",
                    language=self.language_name,
                    location="File-level",
                    detected_issue=f"Calculation complexity is {volume:.0f} (recommended: under 1000)",
                    metric_values={"halstead_volume": volume},
                    rule="Calculation Complexity Limit",
                    static_analysis=f"Halstead volume: {volume:.1f}",
                    refactoring_hint="// Cache compound sub-expressions into descriptive constants.",
                )
            )
        elif 500 <= volume < 1000:
            findings.append(
                RecommendationFinding(
                    title="Your code has many calculations and operations.",
                    problem=f"This code uses many expressions and variables (complexity: {volume:.0f}).",
                    why_it_matters="Simplifying steps makes it easier for others (and your future self) to follow the math.",
                    what_to_do="Store long calculations in clearly named helper variables.",
                    expected_benefit="Makes the purpose of each step obvious.",
                    how_to_verify="Check that complex expressions are broken down into easy-to-read lines.",
                    severity="MEDIUM",
                    priority="MEDIUM",
                    language=self.language_name,
                    location="File-level",
                    detected_issue=f"Calculation complexity is {volume:.0f}",
                    metric_values={"halstead_volume": volume},
                    rule="Moderate Calculation Complexity (500 <= V < 1000)",
                    static_analysis=f"Halstead volume: {volume:.1f}",
                    refactoring_hint="// Simplify nested operator chains.",
                )
            )

        # 4. Documentation Hygiene
        if loc >= 50 and comments == 0:
            findings.append(
                RecommendationFinding(
                    title="Add helpful explanations to your code.",
                    problem=f"This file has {loc:.0f} lines of code, but does not have any comments explaining what it does.",
                    why_it_matters="Comments help beginners, team members, and future you quickly understand why the code was written this way.",
                    what_to_do="Add a short sentence above main functions explaining what they do and what inputs they expect.",
                    expected_benefit="Anyone reading your code can understand how it works in seconds.",
                    how_to_verify="Check that every major function has a brief explanatory note.",
                    severity="LOW",
                    priority="LOW",
                    language=self.language_name,
                    location="File-level",
                    detected_issue=f"0 comment lines across {loc:.0f} lines of code",
                    metric_values={"loc": loc, "comments": comments},
                    rule="Code Quality Hygiene: Documentation",
                    static_analysis="Metric check: lOComment = 0",
                    refactoring_hint="// Document the purpose, inputs, and expected return value for public interfaces.",
                )
            )

        return findings
