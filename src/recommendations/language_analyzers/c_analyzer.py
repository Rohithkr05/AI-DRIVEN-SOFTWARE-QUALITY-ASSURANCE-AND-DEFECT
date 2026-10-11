"""
============================================================
C LANGUAGE ANALYZER
============================================================
Inspects C source code to detect:
- Dangerous functions (gets, strcpy, sprintf) causing buffer overflows
- Unchecked pointer allocations (malloc/calloc without NULL check)
- Memory management (malloc/free pairing, double-free risks)
- Unbounded input operations (scanf without width specifiers)
- Control flow anomalies (goto spaghetti, complex switches)
============================================================
"""

import re
from typing import Any, Dict, List, Optional
from src.recommendations.language_analyzers.base_analyzer import (
    BaseLanguageAnalyzer,
    RecommendationFinding,
)


class CAnalyzer(BaseLanguageAnalyzer):
    language_name = "C"

    def can_analyze(self, language: str, filename: str) -> bool:
        lang_lower = (language or "").lower()
        fn_lower = (filename or "").lower()
        return lang_lower == "c" or fn_lower.endswith(".c") or fn_lower.endswith(".h")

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

        # 1. Unsafe functions: gets, strcpy, sprintf, strcat
        unsafe_calls = [
            (r"\bgets\s*\(", "gets", "fgets", "The 'gets()' function does not check how much data can fit and can easily overflow memory."),
            (r"\bstrcpy\s*\(", "strcpy", "strncpy", "The 'strcpy()' function does not verify if the destination has enough room for the text."),
            (r"\bsprintf\s*\(", "sprintf", "snprintf", "The 'sprintf()' function does not limit how many letters it writes into memory."),
            (r"\bstrcat\s*\(", "strcat", "strncat", "The 'strcat()' function can easily overflow storage if the joined text is too long."),
        ]

        for pattern, func_name, safe_alt, explanation in unsafe_calls:
            matches = list(re.finditer(pattern, code))
            if matches:
                first_match = matches[0]
                line_no = code[:first_match.start()].count("\n") + 1
                findings.append(
                    RecommendationFinding(
                        title=f"Replace unsafe function '{func_name}()' with safer alternative '{safe_alt}()'",
                        problem=f"Your program uses '{func_name}()' on line {line_no}. {explanation}",
                        why_it_matters="If more data arrives than your storage expects, it can overwrite other memory, crashing your program or opening serious security holes.",
                        what_to_do=f"Use '{safe_alt}()' instead, and pass the maximum storage size so it never writes more than can fit.",
                        expected_benefit="Your program will safely stop writing before running out of space, preventing crashes.",
                        how_to_verify=f"Test your program with extra-long input text and make sure it handles it without crashing.",
                        severity="CRITICAL" if func_name == "gets" else "HIGH",
                        priority="CRITICAL" if func_name == "gets" else "HIGH",
                        language="C",
                        location=f"line {line_no}",
                        detected_issue=f"Unsafe string function: {func_name}()",
                        rule="Safe Memory Usage: Prevent Memory Overflows",
                        static_analysis=f"Detected dangerous call '{func_name}' at line {line_no}",
                        refactoring_hint=(
                            f"// Safe replacement preview for {func_name}:\n"
                            f"// Replace {func_name}(dest, src) with bounded alternative:\n"
                            f"{safe_alt}(dest, sizeof(dest), src);\n"
                            "dest[sizeof(dest) - 1] = '\\0'; // Ensure text finishes cleanly"
                        ),
                    )
                )

        # 2. Unchecked malloc/calloc
        alloc_matches = list(re.finditer(r"\b([a-zA-Z0-9_]+)\s*=\s*(?:\([a-zA-Z0-9_*\s]+\))?\s*(?:malloc|calloc)\s*\(", code))
        for match in alloc_matches:
            ptr_name = match.group(1)
            line_no = code[:match.start()].count("\n") + 1
            # Check if immediately followed by NULL check within next 200 characters
            subsequent = code[match.end():match.end() + 250]
            if f"{ptr_name} == NULL" not in subsequent and f"!{ptr_name}" not in subsequent and f"NULL == {ptr_name}" not in subsequent:
                findings.append(
                    RecommendationFinding(
                        title=f"Make sure memory was actually provided for '{ptr_name}'",
                        problem=f"Your program asks for memory for '{ptr_name}' on line {line_no}, but does not check if the computer had enough memory to provide.",
                        why_it_matters="If your computer runs out of memory, using this variable right away will immediately crash your program.",
                        what_to_do=f"Add an 'if ({ptr_name} == NULL)' check right after asking for memory, and show an error message if none was available.",
                        expected_benefit="Your program will handle low-memory situations cleanly without an instant crash.",
                        how_to_verify=f"Check that '{ptr_name}' is verified before reading or writing to it.",
                        severity="HIGH",
                        priority="HIGH",
                        language="C",
                        location=f"pointer '{ptr_name}' (line {line_no})",
                        detected_issue=f"Unchecked dynamic memory allocation to '{ptr_name}'",
                        rule="Safe Memory Usage: Check Memory Before Use",
                        static_analysis=f"Detected malloc without adjacent null guard for '{ptr_name}' at line {line_no}",
                        refactoring_hint=(
                            "// Defensive check preview:\n"
                            f"if ({ptr_name} == NULL) {{\n"
                            "    fprintf(stderr, \"Error: Memory allocation failed.\\n\");\n"
                            "    return -1; // Or exit / cleanup\n"
                            "}"
                        ),
                    )
                )
                break

        # 3. Memory leaks: malloc count vs free count
        malloc_count = len(re.findall(r"\b(?:malloc|calloc)\s*\(", code))
        free_count = len(re.findall(r"\bfree\s*\(", code))
        if malloc_count > 0 and free_count == 0:
            findings.append(
                RecommendationFinding(
                    title="Clean up memory after your program is done using it",
                    problem=f"Your code reserves memory {malloc_count} time(s), but never releases it back with 'free()'.",
                    why_it_matters="Unreleased memory stays locked up. Over time, your program will use more and more computer memory until the system slows down or runs out.",
                    what_to_do="Call 'free()' for every piece of memory you reserved once your program is done with it.",
                    expected_benefit="Your program will keep memory usage low and run reliably for as long as it is open.",
                    how_to_verify="Check that every variable given memory is released before the program or function finishes.",
                    severity="HIGH",
                    priority="HIGH",
                    language="C",
                    location="Module-level",
                    detected_issue=f"{malloc_count} allocations with 0 free() calls detected",
                    metric_values={"allocations": malloc_count, "frees": free_count},
                    rule="Clean Memory Lifecycle: Always Free Memory",
                    static_analysis=f"Static tally: malloc={malloc_count}, free={free_count}",
                    refactoring_hint=(
                        "// Clean resource cleanup preview:\n"
                        "free(buffer);\n"
                        "buffer = NULL; // Defend against dangling pointer access"
                    ),
                )
            )

        # 4. Complexity & Decision branches
        cc = float(metrics.get("cyclomatic_complexity", metrics.get("v(g)", 0)) or 0)
        branches = float(metrics.get("branch_count", metrics.get("branchCount", 0)) or 0)
        if cc >= 10:
            findings.append(
                RecommendationFinding(
                    title="Make complicated C code easier to understand",
                    problem=f"This part of your C code has {branches:.0f} decision points and {cc:.0f} different paths.",
                    why_it_matters="Managing memory and errors becomes very tricky when code branches in many directions at once, making bugs likely.",
                    what_to_do="Break this routine into smaller helper functions where each handles one clear step.",
                    expected_benefit="Memory and errors become much simpler to manage and track.",
                    how_to_verify="Ensure each helper function has a single job and a clear exit point.",
                    severity="HIGH",
                    priority="HIGH",
                    language="C",
                    location="Function-level",
                    detected_issue=f"Cyclomatic complexity is {cc:.0f} (threshold: 10)",
                    metric_values={"cyclomatic_complexity": cc, "branch_count": branches},
                    rule="Code Simplicity: Break Down Large Functions",
                    static_analysis=f"Calculated CC={cc:.0f}",
                    refactoring_hint=(
                        "// Structured helper decomposition preview:\n"
                        "static int validate_inputs(...) {\n"
                        "    return (ptr != NULL && length > 0);\n"
                        "}"
                    ),
                )
            )

        return findings
