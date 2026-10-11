"""
============================================================
CODEGUARD AI – UNIVERSAL, LANGUAGE-AWARE RECOMMENDATION ENGINE
============================================================

Analyzes actual uploaded source code, extracted metrics, language-specific
static analysis, and ML defect signals to generate beginner-friendly,
evidence-based software quality recommendations.

STRUCTURE OF EVERY RECOMMENDATION:
-----------------------------------
- What is the problem? (Clear explanation in simple language)
- Why does it matter? (How it impacts maintenance, bugs, or testing)
- What should I do? (Concrete, practical remediation steps)
- Expected benefit (Realistic improvement)
- How can I verify it? (Metrics, tests, or static checks to repeat)
- Technical details (Collapsible section with actual language, location, rule, and values)

PRIORITY DETERMINATION:
-----------------------
- CRITICAL: Severe structural complexity, critical hybrid risk (>=0.70), high ML defect probability (>=0.70), or chronic recurring defects (>=3).
- HIGH: High complexity (CC >= 10), high branches (>= 10), high ML defect probability (>= 0.50), monolithic size (LOC >= 200), excessive Halstead (>= 1000), or recurring issue (>= 2).
- MEDIUM: Moderate complexity (7 <= CC < 10), elevated branches (7 <= Branches < 10), moderate ML probability (>= 0.30), growing size (100 <= LOC < 200), or moderate Halstead (>= 500).
- LOW: Documentation hygiene (LOC >= 50 with 0 comments), formatting, and accessibility metadata.

CLEAN CODE PRINCIPLE:
---------------------
If no actionable quality issues are detected, the engine returns an empty
list without fabricating problems or generic warnings.
============================================================
"""

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.recommendations.language_analyzers import (
    get_language_analyzer,
    get_supported_languages,
    BaseLanguageAnalyzer,
    RecommendationFinding,
)


VALID_PRIORITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
VALID_SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
VALID_SOURCES = ("RULE_BASED", "ML_SIGNAL", "HISTORICAL_PATTERN")
VALID_STATUSES = ("PENDING", "IN_PROGRESS", "COMPLETED", "DISMISSED")


def _utc_now() -> str:
    """Return ISO 8601 UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


class RecommendationEngine:
    """
    Universal, Language-Aware Quality Recommendation Engine.
    Dispatches to language-specific analyzers and synthesizes ML and historical signals.
    """

    def __init__(self):
        pass

    def generate_recommendations(
        self,
        analysis_data: Dict[str, Any],
        project_id: Optional[str] = None,
        analysis_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Synthesize language-aware recommendations from actual code, metrics, and models.
        """
        if not analysis_data or not isinstance(analysis_data, dict):
            return []

        # ----------------------------------------------------
        # 1. Normalize inputs & metadata
        # ----------------------------------------------------
        file_dict = analysis_data.get("file") or {}
        language = file_dict.get("language") or analysis_data.get("programming_language") or ""
        filename = file_dict.get("name") or analysis_data.get("filename") or ""

        # Extract source code if passed in data or reachable from file path
        source_code = analysis_data.get("source_code") or ""
        if not source_code and file_dict.get("path"):
            try:
                p = Path(file_dict["path"])
                if p.exists() and p.is_file():
                    source_code = p.read_text(encoding="utf-8", errors="replace")
            except Exception:
                pass

        # Normalize metrics dictionary
        metrics = analysis_data.get("metrics") or {}
        if not metrics and "loc" in analysis_data:
            metrics = analysis_data

        # AI and Hybrid Analysis inputs
        ai_data = analysis_data.get("ai_analysis") or {}
        ai_probability = float(
            ai_data.get("defect_probability", analysis_data.get("ai_defect_probability", 0.0)) or 0.0
        )

        code_quality = analysis_data.get("code_quality") or {}
        code_risk_score = float(
            code_quality.get("risk_score", analysis_data.get("structural_risk", 0.0)) or 0.0
        )

        hybrid_data = analysis_data.get("hybrid_analysis") or {}
        hybrid_score = float(
            hybrid_data.get("hybrid_score", analysis_data.get("hybrid_risk", 0.0)) or 0.0
        )
        final_risk_level = str(
            hybrid_data.get("final_risk_level", analysis_data.get("final_risk_level", "UNKNOWN"))
        ).upper()

        # ----------------------------------------------------
        # 2. Run Language-Aware Static Analysis
        # ----------------------------------------------------
        analyzer: BaseLanguageAnalyzer = get_language_analyzer(language, filename)
        findings: List[RecommendationFinding] = analyzer.analyze(
            source_code=source_code,
            metrics=metrics,
            filename=filename,
            ai_data=ai_data,
            hybrid_data=hybrid_data,
        )

        # ----------------------------------------------------
        # 3. Synthesize ML Defect Signals (XGBoost Prediction)
        # ----------------------------------------------------
        if ai_probability >= 0.70:
            is_crit = (hybrid_score >= 0.70 or code_risk_score >= 0.40)
            findings.append(
                RecommendationFinding(
                    title="This code looks similar to patterns that often cause bugs.",
                    problem=(
                        f"Our analysis found patterns in this code that commonly lead to bugs "
                        f"(pattern match: {ai_probability * 100:.0f}%). "
                        "Note: This is an automated warning based on code patterns, not a confirmed bug."
                    ),
                    why_it_matters="Code with these patterns is more likely to fail when unusual inputs or unexpected situations occur.",
                    what_to_do="Write tests for different situations, including empty inputs, strange characters, and edge cases.",
                    expected_benefit="Catches mistakes before you share or run your program.",
                    how_to_verify="Test your program with different inputs and check that it handles them without errors.",
                    severity="CRITICAL" if is_crit else "HIGH",
                    priority="CRITICAL" if is_crit else "HIGH",
                    source="ML_SIGNAL",
                    language=analyzer.language_name,
                    location="Module-level",
                    detected_issue=f"Pattern match for defect-prone code is {ai_probability * 100:.0f}%",
                    metric_values={
                        "ai_defect_probability": ai_probability,
                        "defect_probability_percent": round(ai_probability * 100, 2),
                    },
                    rule="XGBoost Defect Classification Model",
                    static_analysis=f"ML probability: {ai_probability * 100:.1f}%",
                    refactoring_hint=(
                        "// Defensive parameter validation & assertions preview:\n"
                        "if (!isValid(input)) {\n"
                        "    throw new IllegalArgumentException('Invalid parameter bounds');\n"
                        "}"
                    ),
                )
            )
        elif 0.50 <= ai_probability < 0.70:
            findings.append(
                RecommendationFinding(
                    title="Review this code carefully for unexpected problems.",
                    problem=(
                        f"Our analysis noticed some patterns that might lead to bugs under certain conditions "
                        f"(pattern match: {ai_probability * 100:.0f}%). "
                        "Note: This is an automated warning based on code patterns, not a confirmed bug."
                    ),
                    why_it_matters="Certain conditions might cause this part of your program to behave unexpectedly.",
                    what_to_do="Check your code step-by-step and make sure each choice handles edge cases properly.",
                    expected_benefit="Makes your program more reliable and prevents unexpected crashes.",
                    how_to_verify="Run tests covering typical and unusual user inputs.",
                    severity="MEDIUM",
                    priority="HIGH",
                    source="ML_SIGNAL",
                    language=analyzer.language_name,
                    location="Module-level",
                    detected_issue=f"Pattern match for defect-prone code is {ai_probability * 100:.0f}%",
                    metric_values={"ai_defect_probability": ai_probability},
                    rule="XGBoost Defect Probability (50% - 70%)",
                    static_analysis=f"ML probability: {ai_probability * 100:.1f}%",
                    refactoring_hint="// Add targeted test assertions for all nominal and edge execution cases.",
                )
            )
        elif 0.30 <= ai_probability < 0.50 and not any(f.source == "ML_SIGNAL" for f in findings):
            findings.append(
                RecommendationFinding(
                    title="Test more parts of your program.",
                    problem=f"Testing key parts of your program ensures that future changes don't accidentally break working features.",
                    why_it_matters="Without tests, even small updates can cause unexpected errors.",
                    what_to_do="Add a few tests that check whether your functions return the expected results.",
                    expected_benefit="Gives you confidence that your program works as expected.",
                    how_to_verify="Run your test script to confirm all checks pass.",
                    severity="LOW",
                    priority="MEDIUM",
                    source="ML_SIGNAL",
                    language=analyzer.language_name,
                    location="Module-level",
                    detected_issue=f"Defect pattern indicator is {ai_probability * 100:.0f}%",
                    metric_values={"ai_defect_probability": ai_probability},
                    rule="XGBoost Moderate Baseline Signal",
                    static_analysis=f"ML probability: {ai_probability * 100:.1f}%",
                    refactoring_hint="// Maintain baseline regression test suite.",
                )
            )

        # ----------------------------------------------------
        # 4. Synthesize Composite Hybrid Risk (ML + Metrics)
        # ----------------------------------------------------
        if hybrid_score >= 0.70:
            findings.append(
                RecommendationFinding(
                    title="Some parts of your code are too complicated.",
                    problem=f"This code combines multiple complicated structures and pattern risks (overall complexity score: {hybrid_score:.2f}).",
                    why_it_matters="When code is both complicated and hard to predict, finding and fixing bugs becomes very slow and frustrating.",
                    what_to_do="Break complicated sections into smaller steps and test each step individually.",
                    expected_benefit="Makes your code much easier to understand, fix, and build upon.",
                    how_to_verify="Re-run analysis to confirm the complexity score drops below 0.50.",
                    severity="CRITICAL",
                    priority="CRITICAL",
                    source="ML_SIGNAL",
                    language=analyzer.language_name,
                    location="Module-level",
                    detected_issue=f"Composite complexity score is {hybrid_score:.2f} (threshold: 0.70)",
                    metric_values={"hybrid_score": hybrid_score, "ai_probability": ai_probability},
                    rule="Composite Hybrid Risk Assessment (>= 0.70)",
                    static_analysis=f"Hybrid score: {hybrid_score:.2f}",
                    refactoring_hint="// Decompose high-complexity routines and establish unit test suites.",
                )
            )

        # ----------------------------------------------------
        # 5. Synthesize Historical Recurrence Patterns (SQLite)
        # ----------------------------------------------------
        if project_id:
            try:
                from backend import database as db
                insights = db.get_historical_insights(project_id)
                recurring = insights.get("recurring_issues") or []
                for item in recurring:
                    rec_title = item.get("title", "")
                    occurrences = int(item.get("occurrences", 0))
                    if occurrences >= 2 and rec_title:
                        # Clean repetitive prefixes if any
                        clean_rec_title = rec_title
                        for prefix in (
                            "This problem has appeared before:",
                            "Persistent Quality Pattern:",
                            "Resolve Chronic Recurring Pattern:",
                            "Resolve:",
                        ):
                            clean_rec_title = clean_rec_title.replace(prefix, "").strip()

                        hist_priority = "CRITICAL" if occurrences >= 3 else "HIGH"
                        findings.append(
                            RecommendationFinding(
                                title=f"This problem has appeared before: {clean_rec_title}",
                                problem=f"We found this same problem in {occurrences} previous analyses.",
                                why_it_matters="Because this problem keeps showing up, fixing it now will save you from having to deal with it again later.",
                                what_to_do="Fix the underlying cause and automatically check your code whenever you update it.",
                                expected_benefit="Solves the problem once and for all so it does not return.",
                                how_to_verify="Check that future analyses no longer flag this problem.",
                                severity="HIGH" if hist_priority == "HIGH" else "CRITICAL",
                                priority=hist_priority,
                                source="HISTORICAL_PATTERN",
                                language=analyzer.language_name,
                                location="Project-level",
                                detected_issue=f"We found this same problem in {occurrences} previous analyses",
                                metric_values={"occurrences": occurrences, "project_id": project_id},
                                rule="Project Historical Trend Monitoring",
                                static_analysis=f"Historical recurrence count: {occurrences}",
                                refactoring_hint="// Configure CI gate or pre-commit hook to prevent regression.",
                            )
                        )
            except Exception:
                pass

        # ----------------------------------------------------
        # 6. Deduplicate & Format into Recommendation Dictionaries
        # ----------------------------------------------------
        recommendations: List[Dict[str, Any]] = []
        seen_titles = set()

        for finding in findings:
            if finding.title in seen_titles:
                continue
            seen_titles.add(finding.title)

            rec_dict = finding.to_dict()
            rec_id = str(uuid.uuid4())
            ts = _utc_now()

            recommendations.append({
                "recommendation_id": rec_id,
                "project_id": project_id or "",
                "analysis_id": analysis_id,
                "title": rec_dict["title"],
                "description": rec_dict["description"],
                "detected_issue": rec_dict["detected_issue"],
                "problem": rec_dict.get("problem", ""),
                "why_it_matters": rec_dict.get("why_it_matters", ""),
                "what_to_do": rec_dict.get("what_to_do", ""),
                "evidence": rec_dict["evidence"],
                "severity": rec_dict["severity"],
                "priority": rec_dict["priority"],
                "suggested_action": rec_dict["suggested_action"],
                "expected_benefit": rec_dict["expected_benefit"],
                "verification_method": rec_dict["verification_method"],
                "source_of_recommendation": rec_dict["source_of_recommendation"],
                "status": "PENDING",
                "created_at": ts,
                "updated_at": ts,
            })

        # ----------------------------------------------------
        # 7. Sort by Priority: CRITICAL -> HIGH -> MEDIUM -> LOW
        # ----------------------------------------------------
        priority_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
        recommendations.sort(
            key=lambda r: (priority_order.get(r["priority"], 99), r["title"])
        )

        return recommendations

    def generate_optimization_plan(
        self, recommendations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Group recommendations into a structured, phased optimization plan.
        Tiers:
          Phase 1: Immediate Architectural & Defect Remediation (CRITICAL)
          Phase 2: Structural Refactoring & Complexity Reduction (HIGH)
          Phase 3: Quality Modernization & Moderate Optimization (MEDIUM)
          Phase 4: Code Cleanliness & Documentation Hygiene (LOW)
        """
        critical_items = [r for r in recommendations if r.get("priority") == "CRITICAL"]
        high_items = [r for r in recommendations if r.get("priority") == "HIGH"]
        medium_items = [r for r in recommendations if r.get("priority") == "MEDIUM"]
        low_items = [r for r in recommendations if r.get("priority") == "LOW"]

        phases = []

        if critical_items:
            phases.append({
                "phase_number": 1,
                "phase_name": "Step 1 – Fix the biggest problems.",
                "priority_target": "CRITICAL",
                "item_count": len(critical_items),
                "action_items": critical_items,
                "what_to_improve": "Complicated code sections and patterns that are likely to cause bugs.",
                "why_it_matters": "Fixing the most serious problems first prevents crashes and keeps your program working reliably.",
                "estimated_impact": "Fixing these issues prevents crashes and keeps your program working reliably.",
            })

        if high_items:
            phases.append({
                "phase_number": 2,
                "phase_name": "Step 2 – Organize your code.",
                "priority_target": "HIGH",
                "item_count": len(high_items),
                "action_items": high_items,
                "what_to_improve": "Files and functions that are too large or have too many decisions.",
                "why_it_matters": "Organizing your code makes it much easier to read, update, and share with others.",
                "estimated_impact": "Breaking big sections into smaller parts makes your code simple and easy to navigate.",
            })

        if medium_items:
            phases.append({
                "phase_number": 3,
                "phase_name": "Step 3 – Test your program.",
                "priority_target": "MEDIUM",
                "item_count": len(medium_items),
                "action_items": medium_items,
                "what_to_improve": "Logic paths and operations that need verification.",
                "why_it_matters": "Testing helps you spot mistakes early before anyone else runs into them.",
                "estimated_impact": "Writing clear tests ensures your code does exactly what you expect.",
            })

        if low_items:
            phases.append({
                "phase_number": 4,
                "phase_name": "Step 4 – Keep your code in good shape.",
                "priority_target": "LOW",
                "item_count": len(low_items),
                "action_items": low_items,
                "what_to_improve": "Explanations, comments, and general cleanliness.",
                "why_it_matters": "Adding helpful notes helps you and other people understand what the code does months from now.",
                "estimated_impact": "Keeps your project tidy and welcoming for anyone reading it.",
            })

        return {
            "total_recommendations": len(recommendations),
            "critical_count": len(critical_items),
            "high_count": len(high_items),
            "medium_count": len(medium_items),
            "low_count": len(low_items),
            "total_phases": len(phases),
            "phases": phases,
            "generated_at": _utc_now(),
        }


# Convenience singleton
_engine_instance = RecommendationEngine()


def generate_recommendations(
    analysis_data: Dict[str, Any],
    project_id: Optional[str] = None,
    analysis_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Generate structured quality recommendations from analysis data."""
    return _engine_instance.generate_recommendations(
        analysis_data=analysis_data,
        project_id=project_id,
        analysis_id=analysis_id,
    )


def generate_optimization_plan(
    recommendations: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Build phased optimization plan from recommendation items."""
    return _engine_instance.generate_optimization_plan(recommendations)
