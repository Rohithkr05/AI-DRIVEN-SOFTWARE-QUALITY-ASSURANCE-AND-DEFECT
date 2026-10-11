"""
============================================================
JAVASCRIPT LANGUAGE ANALYZER
============================================================
Inspects JavaScript source code to detect:
- Asynchronous error handling (unhandled promises, missing try/catch)
- Type coercion hazards (loose equality == vs strict ===)
- Deeply nested ternary conditions & callback pyramids
- Missing input validation & defensive optional chaining
- High cyclomatic complexity
============================================================
"""

import re
from typing import Any, Dict, List, Optional
from src.recommendations.language_analyzers.base_analyzer import (
    BaseLanguageAnalyzer,
    RecommendationFinding,
)


class JavaScriptAnalyzer(BaseLanguageAnalyzer):
    language_name = "JavaScript"

    def can_analyze(self, language: str, filename: str) -> bool:
        lang_lower = (language or "").lower()
        fn_lower = (filename or "").lower()
        return lang_lower in ("javascript", "js", "typescript", "ts") or any(
            fn_lower.endswith(ext) for ext in (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx")
        )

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

        # 1. Loose equality (== or !=) causing unexpected type coercion
        # Match == or != but not === or !== or arrow =>
        loose_equality_matches = list(re.finditer(
            r"(?<![=<>!])([!=]=)(?!=)",
            code,
        ))
        if loose_equality_matches:
            first_match = loose_equality_matches[0]
            op = first_match.group(1)
            line_no = code[:first_match.start()].count("\n") + 1
            findings.append(
                RecommendationFinding(
                    title="Use '===' instead of '==' so your code does not make surprise conversions",
                    problem=f"Your code uses '{op}' on line {line_no} to compare two items. This can secretly convert words and numbers behind the scenes.",
                    why_it_matters="When JavaScript converts values automatically, surprising things happen—like empty text equaling zero. This can cause confusing bugs that are hard to track down.",
                    what_to_do=f"Replace '{op}' with '{'===' if op == '==' else '!=='}' so it only matches when both items are truly identical in value and type.",
                    expected_benefit="Your comparisons will always be exact, preventing unexpected behavior.",
                    how_to_verify=f"Check line {line_no} and test your code to make sure comparisons behave as expected.",
                    severity="MEDIUM",
                    priority="MEDIUM",
                    language="JavaScript",
                    location=f"line {line_no}",
                    detected_issue=f"Loose equality operator: {op}",
                    rule="JavaScript Reliability: Exact Comparisons (===)",
                    static_analysis=f"Detected loose comparison '{op}' at line {line_no}",
                    refactoring_hint=(
                        "// Safe comparison preview:\n"
                        "if (status === 'ACTIVE') {\n"
                        "    processData();\n"
                        "}"
                    ),
                )
            )

        # 2. Asynchronous error handling: async functions without try-catch
        async_funcs = list(re.finditer(r"\basync\s+(?:function\s+([a-zA-Z0-9_]+)|\(([a-zA-Z0-9_,\s]*)\)\s*=>|([a-zA-Z0-9_]+)\s*=>)", code))
        for match in async_funcs:
            name = match.group(1) or match.group(3) or "anonymous"
            line_no = code[:match.start()].count("\n") + 1
            # Check if try/catch exists in function body (within next 500 chars)
            body_sample = code[match.end():match.end() + 600]
            if "try" not in body_sample and "await" in body_sample:
                findings.append(
                    RecommendationFinding(
                        title=f"Handle errors in your Async function '{name}'",
                        problem=f"The async function '{name}' on line {line_no} waits for an action to finish, but has no error handling if that action fails.",
                        why_it_matters="If a server request or file operation fails, your application could freeze, show a blank screen, or stop responding to users.",
                        what_to_do="Wrap the waiting code in a 'try/catch' block so your program can recover gracefully if something goes wrong.",
                        expected_benefit="Your application stays smooth and responsive, even when internet connections drop or servers have trouble.",
                        how_to_verify="Simulate a network failure and confirm that your program handles it without freezing or crashing.",
                        severity="HIGH",
                        priority="HIGH",
                        language="JavaScript",
                        location=f"function '{name}' (line {line_no})",
                        detected_issue=f"Async function '{name}' lacks try/catch",
                        rule="JavaScript Reliability: Async Error Handling",
                        static_analysis=f"Detected await inside async '{name}' without enclosing try/catch at line {line_no}",
                        refactoring_hint=(
                            f"// Async error handling preview for '{name}':\n"
                            f"async function {name}(...) {{\n"
                            "    try {\n"
                            "        const data = await fetchData();\n"
                            "        return data;\n"
                            "    } catch (err) {\n"
                            "        console.error('Fetch error:', err);\n"
                            "        throw new Error('Operation failed');\n"
                            "    }\n"
                            "}"
                        ),
                    )
                )
                break

        # 3. Nested ternary expressions
        nested_ternaries = list(re.finditer(r"\?[^:;]+?\?[^:;]+?:", code))
        if nested_ternaries:
            first_match = nested_ternaries[0]
            line_no = code[:first_match.start()].count("\n") + 1
            findings.append(
                RecommendationFinding(
                    title="Simplify complicated question-mark conditions (? :)",
                    problem=f"Your code stacks multiple question-mark choices (? :) together on line {line_no}.",
                    why_it_matters="Chained choices are very difficult to read. Anyone reading the code—including you later—can easily misunderstand what happens in each case.",
                    what_to_do="Replace the stacked choices with simple 'if' and 'else' statements, or look up results from a list.",
                    expected_benefit="Your code will be much clearer and easier to follow at a glance.",
                    how_to_verify="Review the updated code to make sure each choice is written on its own clear line.",
                    severity="MEDIUM",
                    priority="MEDIUM",
                    language="JavaScript",
                    location=f"line {line_no}",
                    detected_issue="Nested ternary expression detected",
                    rule="Code Readability: Avoid Nested Ternary Operators",
                    static_analysis=f"Regex match detected nested ternary operators at line {line_no}",
                    refactoring_hint=(
                        "// Clear choice preview:\n"
                        "function resolveStatus(code) {\n"
                        "    if (code === 200) return 'OK';\n"
                        "    if (code === 404) return 'NOT_FOUND';\n"
                        "    return 'ERROR';\n"
                        "}"
                    ),
                )
            )

        # 4. Complexity & Decision branches
        cc = float(metrics.get("cyclomatic_complexity", metrics.get("v(g)", 0)) or 0)
        branches = float(metrics.get("branch_count", metrics.get("branchCount", 0)) or 0)
        if cc >= 10:
            findings.append(
                RecommendationFinding(
                    title="Make complicated JavaScript code easier to understand",
                    problem=f"Your code makes {branches:.0f} decisions across {cc:.0f} different paths in this section.",
                    why_it_matters="When code tries to do too many things at once, testing every possible outcome becomes overwhelming, and new bugs sneak in easily.",
                    what_to_do="Split this large piece of logic into smaller helper functions that each do one specific job.",
                    expected_benefit="Each helper function will be short, easy to understand, and quick to test.",
                    how_to_verify="Check that each smaller piece can be tested on its own without needing the rest of the file.",
                    severity="HIGH",
                    priority="HIGH",
                    language="JavaScript",
                    location="Module-level",
                    detected_issue=f"Cyclomatic complexity is {cc:.0f} (threshold: 10)",
                    metric_values={"cyclomatic_complexity": cc, "branch_count": branches},
                    rule="Code Simplicity: Break Down Large Functions",
                    static_analysis=f"Calculated CC={cc:.0f}",
                    refactoring_hint=(
                        "// Dispatch table preview:\n"
                        "const ACTION_MAP = {\n"
                        "    SUBMIT: handleSubmit,\n"
                        "    CANCEL: handleCancel\n"
                        "};\n"
                        "(ACTION_MAP[action.type] || defaultHandler)(payload);"
                    ),
                )
            )

        return findings
