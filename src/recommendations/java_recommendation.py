# ============================================================
# JAVA SOURCE CODE ANALYZER & RECOMMENDATION ENGINE
# ============================================================

import re
import sys
from pathlib import Path


# ============================================================
# REMOVE COMMENTS AND STRINGS
# ============================================================

def clean_java_source(source_code):
    """
    Remove comments and string contents so that structural
    analysis focuses on actual Java code.
    """

    # Remove multi-line comments
    source_code = re.sub(
        r"/\*.*?\*/",
        "",
        source_code,
        flags=re.DOTALL
    )

    # Remove single-line comments
    source_code = re.sub(
        r"//.*",
        "",
        source_code
    )

    # Remove string literals
    source_code = re.sub(
        r'"(?:\\.|[^"\\])*"',
        '""',
        source_code
    )

    # Remove character literals
    source_code = re.sub(
        r"'(?:\\.|[^'\\])*'",
        "''",
        source_code
    )

    return source_code


# ============================================================
# NESTING ANALYSIS
# ============================================================

def calculate_max_nesting(source_code):
    """
    Calculate maximum brace nesting depth.
    """

    depth = 0
    max_depth = 0

    for character in source_code:

        if character == "{":
            depth += 1
            max_depth = max(max_depth, depth)

        elif character == "}":
            depth = max(0, depth - 1)

    return max_depth


# ============================================================
# NESTED IF ANALYSIS
# ============================================================

def detect_nested_if(source_code):

    problems = []

    lines = source_code.splitlines()

    if_depth = 0
    max_if_depth = 0

    for line in lines:

        stripped = line.strip()

        if re.search(
            r"\bif\s*\(",
            stripped
        ):
            if_depth += 1

            max_if_depth = max(
                max_if_depth,
                if_depth
            )

        if "}" in stripped and if_depth > 0:

            if_depth -= stripped.count("}")

            if_depth = max(
                0,
                if_depth
            )

    if max_if_depth >= 3:

        problems.append({
            "severity": "HIGH",
            "title": "Deeply Nested Conditions",
            "value": f"{max_if_depth} nested levels",
            "why": (
                "Deeply nested if conditions make Java code "
                "harder to understand, test, and maintain."
            ),
            "solution": (
                "Extract complex conditions into smaller methods, "
                "use early returns where appropriate, and reduce "
                "the nesting depth."
            )
        })

    elif max_if_depth == 2:

        problems.append({
            "severity": "MEDIUM",
            "title": "Nested If Conditions",
            "value": "2 nested levels",
            "why": (
                "Nested conditions increase the number of execution "
                "paths and can make the code harder to maintain."
            ),
            "solution": (
                "Simplify the conditions or move part of the decision "
                "logic into a separate method."
            )
        })

    return problems


# ============================================================
# IF / ELSE-IF CHAIN ANALYSIS
# ============================================================

def detect_long_if_chain(source_code):

    problems = []

    lines = source_code.splitlines()

    longest_chain = 0
    current_chain = 0

    for line in lines:

        stripped = line.strip()

        if re.search(
            r"\bif\s*\(",
            stripped
        ):

            current_chain = 1

        elif re.search(
            r"\belse\s+if\s*\(",
            stripped
        ):

            current_chain += 1

        else:

            if current_chain > 0:

                longest_chain = max(
                    longest_chain,
                    current_chain
                )

                current_chain = 0

    longest_chain = max(
        longest_chain,
        current_chain
    )

    if longest_chain >= 5:

        problems.append({
            "severity": "HIGH",
            "title": "Long If-Else-If Chain",
            "value": f"{longest_chain} conditions",
            "why": (
                "Long conditional chains make decision logic "
                "difficult to understand and increase testing effort."
            ),
            "solution": (
                "Consider extracting the decision logic into "
                "smaller methods or using a suitable strategy, "
                "enum, or switch structure."
            )
        })

    elif longest_chain >= 3:

        problems.append({
            "severity": "MEDIUM",
            "title": "Long Conditional Chain",
            "value": f"{longest_chain} conditions",
            "why": (
                "Several consecutive conditions can make "
                "the decision logic harder to follow."
            ),
            "solution": (
                "Simplify the conditions or move related "
                "decision logic into a separate method."
            )
        })

    return problems


# ============================================================
# NESTED LOOP ANALYSIS
# ============================================================

def detect_nested_loops(source_code):

    problems = []

    lines = source_code.splitlines()

    loop_depth = 0
    max_loop_depth = 0

    loop_pattern = re.compile(
        r"\b(for|while)\s*\("
    )

    for line in lines:

        stripped = line.strip()

        if loop_pattern.search(stripped):

            loop_depth += 1

            max_loop_depth = max(
                max_loop_depth,
                loop_depth
            )

        if "}" in stripped and loop_depth > 0:

            loop_depth -= stripped.count("}")

            loop_depth = max(
                0,
                loop_depth
            )

    if max_loop_depth >= 3:

        problems.append({
            "severity": "HIGH",
            "title": "Deeply Nested Loops",
            "value": f"{max_loop_depth} nested loops",
            "why": (
                "Multiple nested loops can significantly increase "
                "execution time and make the code harder to understand."
            ),
            "solution": (
                "Try to reduce loop nesting, extract loop logic into "
                "methods, or use more suitable collection operations."
            )
        })

    elif max_loop_depth == 2:

        problems.append({
            "severity": "MEDIUM",
            "title": "Nested Loops",
            "value": "2 nested loops",
            "why": (
                "Nested loops can increase execution complexity "
                "and make the algorithm harder to maintain."
            ),
            "solution": (
                "Check whether one loop can be simplified or "
                "the processing can be moved into a separate method."
            )
        })

    return problems


# ============================================================
# LARGE METHOD DETECTION
# ============================================================

def detect_large_methods(source_code):

    problems = []

    method_pattern = re.compile(
        r"\b(?:public|private|protected)?\s*"
        r"(?:static\s+)?"
        r"[\w<>\[\], ?]+\s+"
        r"\w+\s*"
        r"\([^)]*\)\s*\{"
    )

    matches = list(
        method_pattern.finditer(source_code)
    )

    lines = source_code.splitlines()

    for match in matches:

        start_position = (
            source_code[:match.start()]
            .count("\n")
        )

        brace_depth = 0
        method_lines = 0
        started = False

        for index in range(
            start_position,
            len(lines)
        ):

            line = lines[index]

            if "{" in line:

                brace_depth += line.count("{")
                started = True

            if started:

                method_lines += 1

            if "}" in line:

                brace_depth -= line.count("}")

                if started and brace_depth <= 0:
                    break

        if method_lines >= 50:

            problems.append({
                "severity": "HIGH",
                "title": "Large Method",
                "value": f"{method_lines} lines",
                "why": (
                    "Very large methods are harder to understand, "
                    "test, debug, and maintain."
                ),
                "solution": (
                    "Break the method into smaller methods, "
                    "each responsible for one clear task."
                )
            })

        elif method_lines >= 30:

            problems.append({
                "severity": "MEDIUM",
                "title": "Long Method",
                "value": f"{method_lines} lines",
                "why": (
                    "Long methods often contain multiple responsibilities "
                    "and require more effort to test and maintain."
                ),
                "solution": (
                    "Consider extracting related blocks into smaller "
                    "methods with clear responsibilities."
                )
            })

    return problems


# ============================================================
# METHOD PARAMETER ANALYSIS
# ============================================================

def detect_many_parameters(source_code):

    problems = []

    method_pattern = re.compile(
        r"\b\w+\s+\w+\s*\(([^)]*)\)"
    )

    for match in method_pattern.finditer(
        source_code
    ):

        parameters = match.group(1).strip()

        if not parameters:
            continue

        parameter_count = len(
            [
                parameter
                for parameter in parameters.split(",")
                if parameter.strip()
            ]
        )

        if parameter_count >= 6:

            problems.append({
                "severity": "HIGH",
                "title": "Too Many Method Parameters",
                "value": f"{parameter_count} parameters",
                "why": (
                    "Methods with many parameters are harder to call, "
                    "test, understand, and maintain."
                ),
                "solution": (
                    "Group related values into an appropriate Java "
                    "class or object and reduce the number of parameters."
                )
            })

        elif parameter_count >= 4:

            problems.append({
                "severity": "MEDIUM",
                "title": "Several Method Parameters",
                "value": f"{parameter_count} parameters",
                "why": (
                    "A method with several parameters can become "
                    "harder to understand and use correctly."
                ),
                "solution": (
                    "Consider grouping related parameters into "
                    "a dedicated object."
                )
            })

    return problems


# ============================================================
# SWITCH / CASE ANALYSIS
# ============================================================

def detect_large_switch(source_code):

    problems = []

    switch_matches = re.finditer(
        r"\bswitch\s*\([^)]*\)\s*\{",
        source_code
    )

    for match in switch_matches:

        start = match.end()

        depth = 1
        position = start

        while (
            position < len(source_code)
            and depth > 0
        ):

            if source_code[position] == "{":
                depth += 1

            elif source_code[position] == "}":
                depth -= 1

            position += 1

        switch_body = source_code[
            start:position
        ]

        case_count = len(
            re.findall(
                r"\bcase\s+",
                switch_body
            )
        )

        if case_count >= 8:

            problems.append({
                "severity": "HIGH",
                "title": "Large Switch Statement",
                "value": f"{case_count} cases",
                "why": (
                    "A large switch statement can make business "
                    "logic difficult to understand and maintain."
                ),
                "solution": (
                    "Consider splitting the logic into smaller "
                    "methods or using polymorphism or a strategy pattern."
                )
            })

        elif case_count >= 5:

            problems.append({
                "severity": "MEDIUM",
                "title": "Large Switch Statement",
                "value": f"{case_count} cases",
                "why": (
                    "Several switch cases can make the decision "
                    "logic harder to maintain."
                ),
                "solution": (
                    "Consider separating related cases or using "
                    "a more modular design."
                )
            })

    return problems


# ============================================================
# TRY / CATCH ANALYSIS
# ============================================================

def detect_exception_complexity(source_code):

    problems = []

    catch_count = len(
        re.findall(
            r"\bcatch\s*\(",
            source_code
        )
    )

    if catch_count >= 5:

        problems.append({
            "severity": "HIGH",
            "title": "Many Exception Handlers",
            "value": f"{catch_count} catch blocks",
            "why": (
                "A large number of exception handlers can indicate "
                "complex error-handling logic."
            ),
            "solution": (
                "Centralize related error handling and avoid catching "
                "exceptions unnecessarily."
            )
        })

    elif catch_count >= 3:

        problems.append({
            "severity": "MEDIUM",
            "title": "Several Exception Handlers",
            "value": f"{catch_count} catch blocks",
            "why": (
                "Multiple catch blocks can make error-handling "
                "logic harder to follow."
            ),
            "solution": (
                "Review whether exception handling can be simplified "
                "or centralized."
            )
        })

    return problems


# ============================================================
# SOURCE FILE SIZE
# ============================================================

def detect_large_file(source_code):

    problems = []

    lines = source_code.splitlines()

    code_lines = [
        line
        for line in lines
        if line.strip()
    ]

    line_count = len(code_lines)

    if line_count >= 500:

        problems.append({
            "severity": "HIGH",
            "title": "Very Large Java Source File",
            "value": f"{line_count} non-empty lines",
            "why": (
                "Very large source files can contain too many "
                "responsibilities and become difficult to maintain."
            ),
            "solution": (
                "Split the class into smaller classes based on "
                "clear responsibilities."
            )
        })

    elif line_count >= 300:

        problems.append({
            "severity": "MEDIUM",
            "title": "Large Java Source File",
            "value": f"{line_count} non-empty lines",
            "why": (
                "Large source files can become harder to navigate "
                "and maintain."
            ),
            "solution": (
                "Consider separating unrelated responsibilities "
                "into different classes."
            )
        })

    return problems


# ============================================================
# DEEP BLOCK NESTING
# ============================================================

def detect_deep_nesting(source_code):

    problems = []

    max_depth = calculate_max_nesting(
        source_code
    )

    if max_depth >= 7:

        problems.append({
            "severity": "HIGH",
            "title": "Deep Code Nesting",
            "value": f"{max_depth} levels",
            "why": (
                "Deep nesting makes program flow difficult to "
                "understand and increases maintenance effort."
            ),
            "solution": (
                "Use smaller methods, guard clauses, early returns, "
                "and simpler control flow to reduce nesting."
            )
        })

    elif max_depth >= 5:

        problems.append({
            "severity": "MEDIUM",
            "title": "Deep Code Nesting",
            "value": f"{max_depth} levels",
            "why": (
                "Deeply nested blocks make the code harder "
                "to read and test."
            ),
            "solution": (
                "Extract nested logic into smaller methods "
                "and simplify the control flow."
            )
        })

    return problems


# ============================================================
# MAIN JAVA SOURCE ANALYSIS
# ============================================================

def analyze_java_source_code(file_path):

    """
    Analyze the actual Java source code and return
    source-specific problems and recommendations.
    """

    file_path = Path(file_path)

    if not file_path.exists():

        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    if file_path.suffix.lower() != ".java":

        raise ValueError(
            "Java source analyzer requires a .java file."
        )

    source_code = file_path.read_text(
        encoding="utf-8"
    )

    if not source_code.strip():

        raise ValueError(
            "The Java source file is empty."
        )

    clean_source = clean_java_source(
        source_code
    )

    problems = []

    # --------------------------------------------------------
    # RUN ALL SOURCE-CODE CHECKS
    # --------------------------------------------------------

    problems.extend(
        detect_nested_if(clean_source)
    )

    problems.extend(
        detect_long_if_chain(clean_source)
    )

    problems.extend(
        detect_nested_loops(clean_source)
    )

    problems.extend(
        detect_large_methods(clean_source)
    )

    problems.extend(
        detect_many_parameters(clean_source)
    )

    problems.extend(
        detect_large_switch(clean_source)
    )

    problems.extend(
        detect_exception_complexity(clean_source)
    )

    problems.extend(
        detect_large_file(clean_source)
    )

    problems.extend(
        detect_deep_nesting(clean_source)
    )

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    high_count = sum(
        1
        for problem in problems
        if problem["severity"] == "HIGH"
    )

    medium_count = sum(
        1
        for problem in problems
        if problem["severity"] == "MEDIUM"
    )

    low_count = sum(
        1
        for problem in problems
        if problem["severity"] == "LOW"
    )

    return {
        "problems": problems,
        "summary": {
            "high": high_count,
            "medium": medium_count,
            "low": low_count
        }
    }


# ============================================================
# TEST MODE
# ============================================================

if __name__ == "__main__":

    if len(sys.argv) != 2:

        print(
            "Usage: python java_recommendation.py <java_file>"
        )

        sys.exit(1)

    file_path = sys.argv[1]

    try:

        result = analyze_java_source_code(
            file_path
        )

        print()
        print("=" * 60)
        print("JAVA SOURCE CODE ANALYSIS")
        print("=" * 60)

        print()

        summary = result["summary"]

        print(
            f"High Problems   : {summary['high']}"
        )

        print(
            f"Medium Problems : {summary['medium']}"
        )

        print(
            f"Low Problems    : {summary['low']}"
        )

        print()

        if not result["problems"]:

            print(
                "No significant Java-specific problems detected."
            )

        else:

            for index, problem in enumerate(
                result["problems"],
                start=1
            ):

                print(
                    f"{index}. "
                    f"[{problem['severity']}] "
                    f"{problem['title']}"
                )

                print(
                    f"   Found: {problem['value']}"
                )

                print(
                    f"   Why: {problem['why']}"
                )

                print(
                    f"   Recommendation: "
                    f"{problem['solution']}"
                )

                print()

        print("=" * 60)

    except Exception as error:

        print(
            f"\nERROR: {error}"
        )

        sys.exit(1)