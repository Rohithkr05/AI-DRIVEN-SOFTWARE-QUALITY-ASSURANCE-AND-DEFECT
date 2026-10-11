"""
============================================================
PYTHON LANGUAGE ANALYZER
============================================================
Inspects Python source code using AST and metrics to identify:
- Complex functions & deep conditional nesting
- Bare exception handlers & swallowed errors
- Missing input validation & defensive checks
- Monolithic functions & code maintainability
============================================================
"""

import ast
from typing import Any, Dict, List, Optional
from src.recommendations.language_analyzers.base_analyzer import (
    BaseLanguageAnalyzer,
    RecommendationFinding,
)


class PythonAnalyzer(BaseLanguageAnalyzer):
    language_name = "Python"

    def can_analyze(self, language: str, filename: str) -> bool:
        lang_lower = (language or "").lower()
        fn_lower = (filename or "").lower()
        return lang_lower == "python" or fn_lower.endswith(".py")

    def analyze(
        self,
        source_code: str,
        metrics: Dict[str, Any],
        filename: str = "",
        ai_data: Optional[Dict[str, Any]] = None,
        hybrid_data: Optional[Dict[str, Any]] = None,
    ) -> List[RecommendationFinding]:
        findings: List[RecommendationFinding] = []
        tree = None

        if source_code and source_code.strip():
            try:
                tree = ast.parse(source_code)
            except SyntaxError as e:
                findings.append(
                    RecommendationFinding(
                        title="Fix the syntax error in your Python code.",
                        problem=f"Your code has a syntax mistake at line {e.lineno}: {e.msg}.",
                        why_it_matters="Programs with syntax mistakes cannot run, test, or be analyzed properly.",
                        what_to_do=f"Fix the typing or punctuation mistake at line {e.lineno}.",
                        expected_benefit="Allows your program to compile and run tests successfully.",
                        how_to_verify="Re-run analysis to confirm the syntax parses without errors.",
                        severity="CRITICAL",
                        priority="CRITICAL",
                        language="Python",
                        location=f"line {e.lineno}",
                        detected_issue=f"SyntaxError: {e.msg}",
                        rule="Python Syntax Compliance",
                        static_analysis=f"ast.parse failed: {e}",
                    )
                )
                return findings

        # 1. AST-based inspection (functions, nesting, exception handling)
        if tree:
            # Check function-level complexity & nesting
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    func_name = node.name
                    func_line = node.lineno
                    
                    # Calculate nesting depth inside this function
                    nested_depths = [0]
                    def _find_nesting(curr_node, depth=0):
                        if isinstance(curr_node, (ast.If, ast.For, ast.While, ast.Try)):
                            curr_depth = depth + 1
                            nested_depths.append(curr_depth)
                            for child in ast.iter_child_nodes(curr_node):
                                _find_nesting(child, curr_depth)
                        else:
                            for child in ast.iter_child_nodes(curr_node):
                                _find_nesting(child, depth)

                    for child in node.body:
                        _find_nesting(child, 0)
                    max_depth = max(nested_depths)

                    # Function length
                    func_loc = getattr(node, "end_lineno", func_line) - func_line + 1

                    if max_depth >= 3:
                        priority = "CRITICAL" if max_depth >= 4 else "HIGH"
                        findings.append(
                            RecommendationFinding(
                                title=f"The function '{func_name}' has too many nested decisions.",
                                problem=f"The function '{func_name}' nests {max_depth} levels of conditions inside each other.",
                                why_it_matters="When conditions are deeply indented inside other conditions, it becomes hard to see which code actually runs.",
                                what_to_do="Return early when inputs are invalid, or move inner blocks into smaller helper functions.",
                                expected_benefit="Makes the code flow in a straight line that is much easier to read and test.",
                                how_to_verify="Check that conditions are nested no more than 2 levels deep.",
                                severity="HIGH" if priority == "HIGH" else "CRITICAL",
                                priority=priority,
                                language="Python",
                                location=f"function '{func_name}' (line {func_line})",
                                detected_issue=f"Conditions are nested {max_depth} levels deep (recommended: 2 or fewer)",
                                metric_values={"nesting_depth": max_depth, "function_loc": func_loc},
                                rule="Python Structural Nesting Limit (max 2)",
                                static_analysis=f"AST detected maximum branch nesting depth of {max_depth} inside '{func_name}'",
                                refactoring_hint=(
                                    f"# Guard clause refactoring preview for '{func_name}':\n"
                                    f"def {func_name}(...):\n"
                                    "    # Return early instead of nesting:\n"
                                    "    if not is_valid_input(data):\n"
                                    "        return None\n"
                                    "    return process_data(data)"
                                ),
                            )
                        )

                    elif func_loc >= 50:
                        findings.append(
                            RecommendationFinding(
                                title=f"The function '{func_name}' is too long.",
                                problem=f"The function '{func_name}' takes up {func_loc} lines and appears to be doing multiple different tasks.",
                                why_it_matters="Long functions are hard to follow and difficult to test piece by piece.",
                                what_to_do="Break this function into two or three smaller functions that each focus on one clear task.",
                                expected_benefit="Each small function will be easy to understand, test, and reuse.",
                                how_to_verify="Check that individual helper functions stay under 25 lines of code.",
                                severity="MEDIUM",
                                priority="MEDIUM",
                                language="Python",
                                location=f"function '{func_name}' (line {func_line})",
                                detected_issue=f"Function length is {func_loc} lines (recommended: under 50)",
                                metric_values={"function_loc": func_loc},
                                rule="Clean Code: Function Length Limit (max 50 LOC)",
                                static_analysis=f"AST calculated span of {func_loc} lines from line {func_line}",
                                refactoring_hint=(
                                    f"# Helper decomposition preview for '{func_name}':\n"
                                    "def step_one(...):\n"
                                    "    ...\n"
                                    "def step_two(...):\n"
                                    "    ..."
                                ),
                            )
                        )

            # Check exception handling patterns (bare except and swallowed exceptions)
            for node in ast.walk(tree):
                if isinstance(node, ast.ExceptHandler):
                    line_no = node.lineno
                    if node.type is None:
                        findings.append(
                            RecommendationFinding(
                                title="Catch specific errors instead of hiding all problems.",
                                problem="The code uses 'except:' without naming the type of error it expects.",
                                why_it_matters="A bare 'except:' catches everything, including when you try to stop the program, hiding the real problem.",
                                what_to_do="Name the specific error you expect, like 'except ValueError:' or 'except Exception:'.",
                                expected_benefit="Makes bugs visible right away so you can fix them quickly.",
                                how_to_verify="Check that every except block names the specific error it handles.",
                                severity="HIGH",
                                priority="HIGH",
                                language="Python",
                                location=f"line {line_no}",
                                detected_issue="Bare except clause detected without error type",
                                rule="PEP 8 / Code Reliability: Avoid Bare Except Clauses (Explicit Exception Catching)",
                                static_analysis=f"AST detected ExceptHandler with type=None at line {line_no}",
                                refactoring_hint=(
                                    "# Specific exception preview:\n"
                                    "try:\n"
                                    "    operation()\n"
                                    "except (ValueError, KeyError) as err:\n"
                                    "    logger.error('Operation failed: %s', err)"
                                ),
                            )
                        )
                    elif len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                        findings.append(
                            RecommendationFinding(
                                title="Do not ignore errors without handling them.",
                                problem="An error handler catches a problem but does nothing, using only 'pass'.",
                                why_it_matters="Ignoring errors quietly can corrupt your program's data without you ever knowing why.",
                                what_to_do="Print an error message, record the error in a log, or return a clear default value.",
                                expected_benefit="Ensures you are alerted whenever something goes wrong.",
                                how_to_verify="Confirm that error handling blocks log an error message or return an explicit fallback value.",
                                severity="MEDIUM",
                                priority="HIGH",
                                language="Python",
                                location=f"line {line_no}",
                                detected_issue="Empty 'except ...: pass' block",
                                rule="Python Reliability: Observable Exception Handling",
                                static_analysis=f"AST detected ExceptHandler with body=[Pass] at line {line_no}",
                                refactoring_hint=(
                                    "# Observable error handling preview:\n"
                                    "except SpecificError as e:\n"
                                    "    logging.warning('Recovered with default: %s', e)\n"
                                    "    return default_value"
                                ),
                            )
                        )

        # 2. Metric-based cross checks (if AST didn't capture or metrics are high)
        cc = float(metrics.get("cyclomatic_complexity", metrics.get("v(g)", 0)) or 0)
        branches = float(metrics.get("branch_count", metrics.get("branchCount", 0)) or 0)
        loc = float(metrics.get("loc", 0) or 0)

        # If overall cyclomatic complexity is high and no function-specific finding was triggered
        if cc >= 10 and not any("nested decisions" in f.title.lower() for f in findings):
            findings.append(
                RecommendationFinding(
                    title="Some parts of your code are too complicated.",
                    problem=f"This code has {cc:.0f} different paths it can follow, making it hard to follow.",
                    why_it_matters="Complicated code requires many tests and makes it easy to introduce new mistakes.",
                    what_to_do="Simplify your conditions and split multi-step logic into smaller functions.",
                    expected_benefit="Makes your code much easier to understand and test.",
                    how_to_verify="Re-run analysis to confirm your code paths drop to 7 or fewer.",
                    severity="HIGH",
                    priority="HIGH",
                    language="Python",
                    location="Module-level",
                    detected_issue=f"Code has {cc:.0f} different execution paths (recommended: 10 or fewer)",
                    metric_values={"cyclomatic_complexity": cc, "branch_count": branches},
                    rule="Structural Complexity Threshold (Paths <= 10)",
                    static_analysis=f"Calculated paths: {cc:.0f}",
                    refactoring_hint=(
                        "# Dispatch table refactoring preview:\n"
                        "HANDLERS = {\n"
                        "    'action_a': handle_a,\n"
                        "    'action_b': handle_b,\n"
                        "}\n"
                        "handler = HANDLERS.get(action_type, default_handler)\n"
                        "handler()"
                    ),
                )
            )

        # Documentation check for non-trivial Python code
        comments = float(metrics.get("comments", metrics.get("lOComment", 0)) or 0)
        if loc >= 40 and comments == 0:
            findings.append(
                RecommendationFinding(
                    title="Add helpful explanations to your code.",
                    problem=f"The module contains {loc:.0f} lines of code, but has no comments explaining what it does.",
                    why_it_matters="Helpful notes make it much easier for you and others to understand how the code works.",
                    what_to_do="Add short notes above functions and classes explaining what they do.",
                    expected_benefit="Anyone reading your code can understand what it does right away.",
                    how_to_verify="Verify that main functions include informative comments.",
                    severity="LOW",
                    priority="LOW",
                    language="Python",
                    location="Module-level",
                    detected_issue=f"0 comment lines across {loc:.0f} lines of code",
                    metric_values={"loc": loc, "comments": comments},
                    rule="PEP 257 Docstring Conventions",
                    static_analysis="Metric check: lOComment = 0",
                    refactoring_hint=(
                        'def calculate_summary(data: list) -> dict:\n'
                        '    """\n'
                        '    Calculate statistical summary for the given dataset.\n'
                        '    :param data: List of numeric values\n'
                        '    :return: Dictionary containing mean, median, and variance\n'
                        '    """'
                    ),
                )
            )

        return findings
