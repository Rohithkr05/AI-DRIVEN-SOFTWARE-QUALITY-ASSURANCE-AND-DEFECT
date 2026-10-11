"""
============================================================
JAVA LANGUAGE ANALYZER
============================================================
Inspects Java source code to detect:
- Complex methods with deep nesting
- Empty catch blocks and generic exception handling
- Class design issues (public mutable fields, lack of encapsulation)
- Resource management (unclosed streams, try-with-resources)
- Missing input validation
============================================================
"""

import re
from typing import Any, Dict, List, Optional
from src.recommendations.language_analyzers.base_analyzer import (
    BaseLanguageAnalyzer,
    RecommendationFinding,
)


class JavaAnalyzer(BaseLanguageAnalyzer):
    language_name = "Java"

    def can_analyze(self, language: str, filename: str) -> bool:
        lang_lower = (language or "").lower()
        fn_lower = (filename or "").lower()
        return lang_lower == "java" or fn_lower.endswith(".java")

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
        lines = code.splitlines()

        # 1. Empty catch blocks (Swallowed exceptions)
        empty_catch_matches = re.finditer(
            r"catch\s*\(([^)]+)\)\s*\{\s*\}",
            code,
            flags=re.MULTILINE,
        )
        for match in empty_catch_matches:
            exc_type = match.group(1).strip()
            # Calculate line number
            line_no = code[:match.start()].count("\n") + 1
            findings.append(
                RecommendationFinding(
                    title="Do not ignore errors with an empty catch block.",
                    problem=f"An empty catch block for '{exc_type}' quietly ignores errors at line {line_no}.",
                    why_it_matters="Ignoring errors quietly can corrupt your program's data without you ever knowing why.",
                    what_to_do="Log the error, show a clear message, or return a safe fallback value.",
                    expected_benefit="Ensures you are alerted whenever something goes wrong.",
                    how_to_verify="Check that every catch block handles or logs the error.",
                    severity="HIGH",
                    priority="HIGH",
                    language="Java",
                    location=f"line {line_no}",
                    detected_issue=f"Empty catch block for '{exc_type}'",
                    rule="Java Clean Code: No Empty Catch Blocks",
                    static_analysis=f"Regex match detected empty catch clause at line {line_no}",
                    refactoring_hint=(
                        "// Proper exception logging preview:\n"
                        f"catch ({exc_type} e) {{\n"
                        "    logger.error(\"Operation failed for input: {}\", e.getMessage(), e);\n"
                        "    throw new ServiceException(\"Failed to process request\", e);\n"
                        "}"
                    ),
                )
            )

        # 2. Resource management: Streams / connections not using try-with-resources
        unclosed_resources = re.finditer(
            r"\b(FileInputStream|FileOutputStream|BufferedReader|BufferedWriter|Connection|Statement|ResultSet)\s+([a-zA-Z0-9_]+)\s*=\s*(?:new|\w+\.)",
            code,
        )
        for match in unclosed_resources:
            res_type = match.group(1)
            var_name = match.group(2)
            line_no = code[:match.start()].count("\n") + 1
            # Check if enclosed in try-with-resources
            surrounding = code[max(0, match.start() - 60):match.start()]
            if "try (" not in surrounding and "try(" not in surrounding:
                findings.append(
                    RecommendationFinding(
                        title="Stream Resource Management: Automatically close files and data streams when finished.",
                        problem=f"The stream resource '{res_type} {var_name}' at line {line_no} does not close automatically.",
                        why_it_matters="If an error occurs before closing, files or network connections stay open and waste computer memory.",
                        what_to_do=f"Wrap the resource declaration inside 'try ({res_type} {var_name} = ...) {{ ... }}' so Java closes it automatically.",
                        expected_benefit="Guarantees that files and connections are always closed safely.",
                        how_to_verify="Confirm all AutoCloseable resources use try-with-resources blocks.",
                        severity="HIGH",
                        priority="HIGH",
                        language="Java",
                        location=f"line {line_no}",
                        detected_issue=f"Resource '{res_type}' is not closed automatically",
                        rule="Java SE 7+ Idiom: Automatic Resource Management",
                        static_analysis=f"Detected raw instantiation of '{res_type}' without try-with-resources at line {line_no}",
                        refactoring_hint=(
                            "// Try-with-resources preview:\n"
                            f"try ({res_type} {var_name} = new {res_type}(...)) {{\n"
                            f"    // Use {var_name} safely\n"
                            "}"
                        ),
                    )
                )
                break  # avoid multiple identical alerts

        # 3. Class encapsulation: Public mutable fields
        public_fields = re.finditer(
            r"^\s*public\s+(?!class|interface|enum|final|static\s+final)([a-zA-Z0-9_<>[\]]+)\s+([a-zA-Z0-9_]+)\s*;",
            code,
            flags=re.MULTILINE,
        )
        for match in public_fields:
            field_type = match.group(1)
            field_name = match.group(2)
            line_no = code[:match.start()].count("\n") + 1
            findings.append(
                RecommendationFinding(
                    title=f"Protect public mutable field '{field_name}' by making it private.",
                    problem=f"The variable '{field_name}' at line {line_no} is public and can be modified by any outside code.",
                    why_it_matters="Allowing other parts of your code to change variables directly can cause unexpected behavior.",
                    what_to_do=f"Make '{field_name}' private and provide getter and setter methods to control how it is updated.",
                    expected_benefit="Prevents accidental changes to your object's data.",
                    how_to_verify="Check that internal variables are declared private.",
                    severity="MEDIUM",
                    priority="MEDIUM",
                    language="Java",
                    location=f"field '{field_name}' (line {line_no})",
                    detected_issue=f"Public variable: public {field_type} {field_name};",
                    rule="Java OOP Design: Encapsulation Principle",
                    static_analysis=f"Regex detected unencapsulated field '{field_name}' at line {line_no}",
                    refactoring_hint=(
                        f"// Encapsulated field preview:\n"
                        f"private {field_type} {field_name};\n\n"
                        f"public {field_type} get{field_name.capitalize()}() {{\n"
                        f"    return this.{field_name};\n"
                        "}\n"
                        f"public void set{field_name.capitalize()}({field_type} {field_name}) {{\n"
                        f"    this.{field_name} = {field_name};\n"
                        "}"
                    ),
                )
            )
            break

        # 4. Method nesting & cyclomatic complexity
        cc = float(metrics.get("cyclomatic_complexity", metrics.get("v(g)", 0)) or 0)
        branches = float(metrics.get("branch_count", metrics.get("branchCount", 0)) or 0)
        loc = float(metrics.get("loc", 0) or 0)

        if cc >= 10:
            findings.append(
                RecommendationFinding(
                    title="Some parts of your code are too complicated.",
                    problem=f"This Java code has many different paths it can follow ({cc:.0f} paths) and makes {branches:.0f} decisions.",
                    why_it_matters="When code has too many paths and conditions, it becomes harder to understand, test, and update without breaking things.",
                    what_to_do="Simplify the many choices your code makes by splitting big methods into smaller helper methods.",
                    expected_benefit="Makes your code much easier to read, test, and maintain.",
                    how_to_verify="Check your code again and verify that the number of paths decreases to 7 or fewer.",
                    severity="HIGH",
                    priority="HIGH",
                    language="Java",
                    location="Method-level",
                    detected_issue=f"Code has {cc:.0f} different execution paths (recommended: 10 or fewer)",
                    metric_values={"cyclomatic_complexity": cc, "branch_count": branches},
                    rule="Clean Architecture: Method Complexity Limit",
                    static_analysis=f"Calculated paths={cc:.0f} and decisions={branches:.0f}",
                    refactoring_hint=(
                        "// Helper method extraction preview:\n"
                        "private boolean isValidTransaction(Request req) {\n"
                        "    return req != null && req.getAmount() > 0;\n"
                        "}"
                    ),
                )
            )

        return findings
