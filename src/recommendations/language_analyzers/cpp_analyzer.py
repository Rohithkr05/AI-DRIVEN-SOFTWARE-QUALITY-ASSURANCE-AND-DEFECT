"""
============================================================
C++ LANGUAGE ANALYZER
============================================================
Inspects C++ source code to detect:
- Raw dynamic allocations (raw new/delete instead of smart pointers / RAII)
- Polymorphic base classes lacking virtual destructors
- Exception slicing (catching by value instead of const reference)
- Unchecked pointer handling
- High cyclomatic complexity & class structure
============================================================
"""

import re
from typing import Any, Dict, List, Optional
from src.recommendations.language_analyzers.base_analyzer import (
    BaseLanguageAnalyzer,
    RecommendationFinding,
)


class CppAnalyzer(BaseLanguageAnalyzer):
    language_name = "C++"

    def can_analyze(self, language: str, filename: str) -> bool:
        lang_lower = (language or "").lower()
        fn_lower = (filename or "").lower()
        return lang_lower in ("c++", "cpp") or any(fn_lower.endswith(ext) for ext in (".cpp", ".cc", ".cxx", ".hpp", ".hxx"))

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

        # 1. Raw new / delete instead of modern RAII / smart pointers
        new_matches = list(re.finditer(r"\bnew\s+([a-zA-Z0-9_<>]+)(?:\[.*?\]|\(.*?\))?", code))
        unique_ptr_count = len(re.findall(r"\b(?:std::unique_ptr|std::make_unique|std::shared_ptr|std::make_shared)\b", code))

        if new_matches and unique_ptr_count == 0:
            first_match = new_matches[0]
            line_no = code[:first_match.start()].count("\n") + 1
            allocated_type = first_match.group(1)
            findings.append(
                RecommendationFinding(
                    title="Use automatic memory tools instead of manual 'new'",
                    problem=f"Your code manually reserves memory using 'new {allocated_type}' on line {line_no}.",
                    why_it_matters="If an error happens before you manually clean it up, the memory stays locked forever, slowly eating up system resources.",
                    what_to_do=f"Use modern C++ smart tools like 'std::make_unique<{allocated_type}>()' or standard lists (like std::vector), which clean themselves up automatically.",
                    expected_benefit="Memory is released automatically as soon as you finish using it, even if an error occurs.",
                    how_to_verify="Check that you don't need manual 'delete' calls to keep memory clean.",
                    severity="HIGH",
                    priority="HIGH",
                    language="C++",
                    location=f"line {line_no}",
                    detected_issue=f"Raw dynamic allocation: new {allocated_type}",
                    rule="Safe Resource Management: Clean Memory Automatically",
                    static_analysis=f"Detected raw 'new' at line {line_no} with 0 smart pointer usages",
                    refactoring_hint=(
                        "// Modern C++ smart pointer preview:\n"
                        "#include <memory>\n"
                        f"auto ptr = std::make_unique<{allocated_type}>(...);\n"
                        "// Memory is automatically released when ptr goes out of scope"
                    ),
                )
            )

        # 2. Exception slicing (catching by value)
        catch_by_value = list(re.finditer(
            r"catch\s*\(\s*(?!const\b)([a-zA-Z0-9_:]+)\s+([a-zA-Z0-9_]+)\s*\)",
            code,
        ))
        for match in catch_by_value:
            exc_type = match.group(1)
            # Ignore primitive types if any, focus on class exceptions
            if exc_type not in ("int", "char", "..."):
                line_no = code[:match.start()].count("\n") + 1
                findings.append(
                    RecommendationFinding(
                        title=f"Catch errors by reference to avoid losing error details for '{exc_type}'",
                        problem=f"Your error catcher on line {line_no} catches '{exc_type}' by copying it, rather than referring to the original error.",
                        why_it_matters="Making a copy can slice off important details about what went wrong, leaving you with incomplete error information.",
                        what_to_do=f"Update your catcher to 'catch (const {exc_type}& e)' so it looks at the original error without making a copy.",
                        expected_benefit="You keep all details about the error, and your program avoids wasting time making unnecessary copies.",
                        how_to_verify="Make sure your error catcher receives and displays the full error message.",
                        severity="MEDIUM",
                        priority="MEDIUM",
                        language="C++",
                        location=f"line {line_no}",
                        detected_issue=f"Catch by value: catch ({exc_type})",
                        rule="Error Handling: Catch Exceptions by Const Reference",
                        static_analysis=f"Regex match detected catch-by-value of '{exc_type}' at line {line_no}",
                        refactoring_hint=(
                            "// Const reference preview:\n"
                            f"catch (const {exc_type}& e) {{\n"
                            "    std::cerr << e.what() << '\\n';\n"
                            "}"
                        ),
                    )
                )
                break

        # 3. Polymorphic base class missing virtual destructor
        has_virtual_method = bool(re.search(r"\bvirtual\s+[a-zA-Z0-9_<>*&\s]+\s+[a-zA-Z0-9_]+\s*\(", code))
        has_virtual_destructor = bool(re.search(r"\bvirtual\s+~[a-zA-Z0-9_]+\s*\(", code))
        if has_virtual_method and not has_virtual_destructor:
            findings.append(
                RecommendationFinding(
                    title="Add a virtual cleanup method to your base class",
                    problem="Your class has flexible methods that other classes can replace, but is missing a virtual cleanup method.",
                    why_it_matters="When an object created from this class is cleaned up, parts of it might not get deleted properly, causing hidden memory leaks.",
                    what_to_do="Add 'virtual ~ClassName() = default;' to your main class so cleanup works properly for all related classes.",
                    expected_benefit="All parts of your objects will be completely cleaned up every time.",
                    how_to_verify="Check that base class pointers properly destroy derived objects.",
                    severity="HIGH",
                    priority="HIGH",
                    language="C++",
                    location="Class-level",
                    detected_issue="Virtual methods present without virtual destructor",
                    rule="Class Safety: Ensure Clean Destructors",
                    static_analysis="Detected virtual function declaration with no virtual ~Destructor match",
                    refactoring_hint=(
                        "// Virtual destructor preview:\n"
                        "class BaseClass {\n"
                        "public:\n"
                        "    virtual ~BaseClass() = default;\n"
                        "    virtual void execute() = 0;\n"
                        "};"
                    ),
                )
            )

        # 4. Complexity checks
        cc = float(metrics.get("cyclomatic_complexity", metrics.get("v(g)", 0)) or 0)
        branches = float(metrics.get("branch_count", metrics.get("branchCount", 0)) or 0)
        if cc >= 10:
            findings.append(
                RecommendationFinding(
                    title="Make complicated C++ code easier to understand",
                    problem=f"This section has {branches:.0f} decision points and {cc:.0f} different paths.",
                    why_it_matters="When objects and decisions get too entangled, it becomes difficult to know where errors occur.",
                    what_to_do="Break large methods into smaller private helper methods that each focus on one clear task.",
                    expected_benefit="Your classes will be cleaner, easier to follow, and simpler to test.",
                    how_to_verify="Test each smaller method individually to verify it behaves correctly.",
                    severity="HIGH",
                    priority="HIGH",
                    language="C++",
                    location="Class-level",
                    detected_issue=f"Cyclomatic complexity is {cc:.0f} (threshold: 10)",
                    metric_values={"cyclomatic_complexity": cc, "branch_count": branches},
                    rule="Code Simplicity: Break Down Large Functions",
                    static_analysis=f"Calculated CC={cc:.0f}",
                    refactoring_hint=(
                        "// Method decomposition preview:\n"
                        "private:\n"
                        "    bool isValidConfig(const Config& cfg) const noexcept;"
                    ),
                )
            )

        return findings
