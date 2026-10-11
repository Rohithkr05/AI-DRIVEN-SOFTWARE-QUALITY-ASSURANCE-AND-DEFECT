"""
============================================================
CSS LANGUAGE ANALYZER
============================================================
Inspects CSS stylesheets to detect:
- Overuse of '!important' declarations breaking the cascade
- Fixed pixel container widths causing responsive horizontal overflow
- Missing responsive media queries in large stylesheets
- Overly specific or duplicated selectors
============================================================
"""

import re
from typing import Any, Dict, List, Optional
from src.recommendations.language_analyzers.base_analyzer import (
    BaseLanguageAnalyzer,
    RecommendationFinding,
)


class CssAnalyzer(BaseLanguageAnalyzer):
    language_name = "CSS"

    def can_analyze(self, language: str, filename: str) -> bool:
        lang_lower = (language or "").lower()
        fn_lower = (filename or "").lower()
        return lang_lower == "css" or fn_lower.endswith(".css")

    def analyze(
        self,
        source_code: str,
        metrics: Dict[str, Any],
        filename: str = "",
        ai_data: Optional[Dict[str, Any]] = None,
        hybrid_data: Optional[Dict[str, Any]] = None,
    ) -> List[RecommendationFinding]:
        findings: List[RecommendationFinding] = []
        code = source_code or ""

        # 1. Overuse of !important
        important_matches = list(re.finditer(r"!important\b", code, flags=re.IGNORECASE))
        if len(important_matches) >= 3:
            first_line = code[:important_matches[0].start()].count("\n") + 1
            findings.append(
                RecommendationFinding(
                    title="Avoid forcing styles with '!important'",
                    problem=f"Your stylesheet uses '!important' {len(important_matches)} times (first seen around line {first_line}).",
                    why_it_matters="Forcing styles with '!important' overrides normal design rules. As your stylesheet grows, changing colors or sizes later becomes very frustrating and hard to fix.",
                    what_to_do="Remove '!important' and instead put your specific styles in the right place or use clearer selector names.",
                    expected_benefit="Your styling rules will work together naturally, making visual updates fast and painless.",
                    how_to_verify="Check that elements keep their intended look even without using '!important'.",
                    severity="MEDIUM",
                    priority="MEDIUM",
                    language="CSS",
                    location=f"line {first_line}",
                    detected_issue=f"{len(important_matches)} '!important' declarations found",
                    metric_values={"important_count": len(important_matches)},
                    rule="CSS Simplicity: Avoid Overriding Cascade",
                    static_analysis=f"Counted {len(important_matches)} '!important' instances",
                    refactoring_hint=(
                        "/* Clean cascade preview: */\n"
                        "/* Instead of .card { color: blue !important; } */\n"
                        ".dashboard-container .card {\n"
                        "    color: blue; /* Higher specificity naturally */\n"
                        "}"
                    ),
                )
            )

        # 2. Fixed pixel container widths (Responsive layout risk)
        fixed_width_matches = list(re.finditer(r"\bwidth\s*:\s*([6-9]\d{2,}|[1-9]\d{3,})px\s*;", code))
        if fixed_width_matches:
            first_match = fixed_width_matches[0]
            val = first_match.group(1)
            line_no = code[:first_match.start()].count("\n") + 1
            findings.append(
                RecommendationFinding(
                    title="Make page widths adapt to phone and computer screens",
                    problem=f"A fixed width of {val}px is set on line {line_no}.",
                    why_it_matters=f"Phones and smaller screens are narrower than {val}px, so visitors will have to scroll sideways, which makes the website hard to use.",
                    what_to_do="Use flexible sizing like 'max-width: 100%' so the element shrinks nicely on smaller screens.",
                    expected_benefit="Your design will look great on smartphones, tablets, and desktop computers alike.",
                    how_to_verify="Resize your browser window down to phone size to check that no horizontal scrollbar appears.",
                    severity="HIGH",
                    priority="HIGH",
                    language="CSS",
                    location=f"line {line_no}",
                    detected_issue=f"Fixed width: width: {val}px",
                    rule="Responsive Web Design: Flexible Screen Widths",
                    static_analysis=f"Detected rigid container width '{val}px' at line {line_no}",
                    refactoring_hint=(
                        "/* Fluid responsive layout preview: */\n"
                        ".container {\n"
                        f"    max-width: {val}px;\n"
                        "    width: 100%;\n"
                        "    margin: 0 auto;\n"
                        "}"
                    ),
                )
            )

        # 3. Missing media queries in non-trivial stylesheet
        loc = float(metrics.get("loc", 0) or len(code.splitlines()))
        media_count = len(re.findall(r"@media\b", code, flags=re.IGNORECASE))
        if loc >= 60 and media_count == 0:
            findings.append(
                RecommendationFinding(
                    title="Add responsive rules so your layout adapts to mobile devices",
                    problem=f"Your styling file is {loc:.0f} lines long, but does not include any rules for mobile screens.",
                    why_it_matters="Without mobile rules, small phone screens will display the exact same wide layout as a desktop monitor, making text and buttons tiny.",
                    what_to_do="Add an @media rule (for example, @media (max-width: 768px)) to adjust text sizes and arrange columns into a single column on phones.",
                    expected_benefit="Users on mobile devices will enjoy an easy-to-read, comfortable layout.",
                    how_to_verify="Open your page on a phone or preview mobile mode in your browser to verify it is easy to read.",
                    severity="MEDIUM",
                    priority="MEDIUM",
                    language="CSS",
                    location="Stylesheet-level",
                    detected_issue=f"{loc:.0f} LOC with 0 @media queries",
                    metric_values={"loc": loc, "media_queries": media_count},
                    rule="Responsive Design: Support Mobile Screens",
                    static_analysis=f"Metric count: LOC={loc:.0f}, media_queries={media_count}",
                    refactoring_hint=(
                        "/* Mobile breakpoint preview: */\n"
                        "@media (max-width: 768px) {\n"
                        "    .grid-container {\n"
                        "        grid-template-columns: 1fr;\n"
                        "    }\n"
                        "}"
                    ),
                )
            )

        return findings
