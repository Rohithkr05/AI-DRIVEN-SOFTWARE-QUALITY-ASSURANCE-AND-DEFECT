import ast
import re
from pathlib import Path


# ============================================================
# SOURCE CODE RECOMMENDATION ENGINE
# ============================================================

def analyze_source_code(file_path):
    """
    Analyze the actual Python source code and generate
    recommendations based on coding patterns.
    """

    file_path = Path(file_path)

    try:
        source_code = file_path.read_text(
            encoding="utf-8"
        )
    except UnicodeDecodeError:
        source_code = file_path.read_text(
            encoding="latin-1"
        )

    recommendations = []

    try:
        tree = ast.parse(source_code)
    except SyntaxError as error:
        return {
            "problems": [
                {
                    "severity": "HIGH",
                    "title": "Syntax Error",
                    "value": str(error),
                    "why": "The Python source code contains a syntax error.",
                    "solution": "Fix the syntax error before running or testing the program."
                }
            ],
            "recommendations": [
                "Fix the syntax error first and then analyze the code again."
            ]
        }

    # ========================================================
    # BASIC CODE INFORMATION
    # ========================================================

    lines = source_code.splitlines()
    total_lines = len(lines)

    # ========================================================
    # 1. NESTED CONDITIONS
    # ========================================================

    nested_if_depths = []

    def check_if_depth(node, depth=0):

        if isinstance(node, ast.If):

            current_depth = depth + 1

            nested_if_depths.append(
                current_depth
            )

            for child in ast.iter_child_nodes(node):
                check_if_depth(
                    child,
                    current_depth
                )

        else:

            for child in ast.iter_child_nodes(node):
                check_if_depth(
                    child,
                    depth
                )

    check_if_depth(tree)

    max_if_depth = (
        max(nested_if_depths)
        if nested_if_depths
        else 0
    )

    if max_if_depth >= 4:

        recommendations.append(
            {
                "severity": "HIGH",
                "title": "Deeply Nested Conditions",
                "value": max_if_depth,
                "why": (
                    "Several conditions are placed inside "
                    "other conditions, making the logic harder "
                    "to understand and test."
                ),
                "solution": (
                    "Use early returns, helper functions, "
                    "or simpler conditions to reduce nesting."
                )
            }
        )

    elif max_if_depth >= 3:

        recommendations.append(
            {
                "severity": "MEDIUM",
                "title": "Nested Conditions",
                "value": max_if_depth,
                "why": (
                    "Some conditions are nested inside other "
                    "conditions, which can make the code harder "
                    "to follow."
                ),
                "solution": (
                    "Consider moving part of the decision logic "
                    "into smaller helper functions."
                )
            }
        )

    # ========================================================
    # 2. NESTED LOOPS
    # ========================================================

    loop_depths = []

    def check_loop_depth(node, depth=0):

        if isinstance(
            node,
            (ast.For, ast.While)
        ):

            current_depth = depth + 1

            loop_depths.append(
                current_depth
            )

            for child in ast.iter_child_nodes(node):
                check_loop_depth(
                    child,
                    current_depth
                )

        else:

            for child in ast.iter_child_nodes(node):
                check_loop_depth(
                    child,
                    depth
                )

    check_loop_depth(tree)

    max_loop_depth = (
        max(loop_depths)
        if loop_depths
        else 0
    )

    if max_loop_depth >= 3:

        recommendations.append(
            {
                "severity": "HIGH",
                "title": "Multiple Nested Loops",
                "value": max_loop_depth,
                "why": (
                    "Multiple loops are placed inside each other. "
                    "This can make the program slower and harder "
                    "to understand."
                ),
                "solution": (
                    "Check whether the loops can be simplified, "
                    "combined, or moved into separate functions."
                )
            }
        )

    elif max_loop_depth == 2:

        recommendations.append(
            {
                "severity": "MEDIUM",
                "title": "Nested Loop",
                "value": max_loop_depth,
                "why": (
                    "A loop is running inside another loop. "
                    "This can increase the amount of processing."
                ),
                "solution": (
                    "Check whether the inner loop can be "
                    "simplified or replaced with a more efficient approach."
                )
            }
        )

    # ========================================================
    # 3. LONG FUNCTIONS
    # ========================================================

    long_functions = []

    for node in ast.walk(tree):

        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef)
        ):

            start_line = node.lineno

            end_line = getattr(
                node,
                "end_lineno",
                start_line
            )

            function_length = (
                end_line - start_line + 1
            )

            if function_length > 50:

                long_functions.append(
                    (
                        node.name,
                        function_length
                    )
                )

    if long_functions:

        longest_function = max(
            long_functions,
            key=lambda item: item[1]
        )

        recommendations.append(
            {
                "severity": "HIGH",
                "title": "Very Long Function",
                "value": (
                    f"{longest_function[0]} "
                    f"({longest_function[1]} lines)"
                ),
                "why": (
                    "A very long function may be doing several "
                    "different tasks at the same time."
                ),
                "solution": (
                    "Break the function into smaller functions "
                    "where each function has one clear responsibility."
                )
            }
        )

    elif any(
        getattr(
            node,
            "end_lineno",
            node.lineno
        ) - node.lineno + 1 > 30
        for node in ast.walk(tree)
        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef)
        )
    ):

        recommendations.append(
            {
                "severity": "MEDIUM",
                "title": "Large Function",
                "value": "30+ lines",
                "why": (
                    "Some functions are becoming large and may "
                    "be harder to understand or test."
                ),
                "solution": (
                    "Consider moving separate tasks into helper functions."
                )
            }
        )

    # ========================================================
    # 4. TOO MANY FUNCTION PARAMETERS
    # ========================================================

    functions_with_many_arguments = []

    for node in ast.walk(tree):

        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef)
        ):

            argument_count = len(
                node.args.args
            )

            if argument_count > 5:

                functions_with_many_arguments.append(
                    (
                        node.name,
                        argument_count
                    )
                )

    if functions_with_many_arguments:

        function_name, argument_count = max(
            functions_with_many_arguments,
            key=lambda item: item[1]
        )

        recommendations.append(
            {
                "severity": "MEDIUM",
                "title": "Too Many Function Parameters",
                "value": (
                    f"{function_name} "
                    f"({argument_count} parameters)"
                ),
                "why": (
                    "Functions with many parameters can be harder "
                    "to call, understand, and maintain."
                ),
                "solution": (
                    "Group related values into a class, object, "
                    "or configuration structure."
                )
            }
        )

    # ========================================================
    # 5. MANY IF / ELIF CONDITIONS
    # ========================================================

    if_nodes = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.If)
    ]

    if len(if_nodes) >= 10:

        recommendations.append(
            {
                "severity": "MEDIUM",
                "title": "Many Decision Statements",
                "value": len(if_nodes),
                "why": (
                    "The code contains many decision statements. "
                    "This creates more possible execution paths."
                ),
                "solution": (
                    "Look for repeated decision logic and consider "
                    "using helper functions, lookup tables, or simpler conditions."
                )
            }
        )

    # ========================================================
    # 6. MANY LOOPS
    # ========================================================

    loop_nodes = [
        node
        for node in ast.walk(tree)
        if isinstance(
            node,
            (ast.For, ast.While)
        )
    ]

    if len(loop_nodes) >= 8:

        recommendations.append(
            {
                "severity": "MEDIUM",
                "title": "Many Loops",
                "value": len(loop_nodes),
                "why": (
                    "The source code contains many loops. "
                    "This may increase processing and make the "
                    "logic harder to follow."
                ),
                "solution": (
                    "Check whether repeated processing can be "
                    "simplified or moved into reusable functions."
                )
            }
        )

    # ========================================================
    # 7. EXCESSIVE PRINT STATEMENTS
    # ========================================================

    print_count = sum(
        1
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "print"
    )

    if print_count >= 10:

        recommendations.append(
            {
                "severity": "LOW",
                "title": "Many Print Statements",
                "value": print_count,
                "why": (
                    "The source code contains many print statements. "
                    "This can make debugging output difficult to manage."
                ),
                "solution": (
                    "Consider using Python's logging module for "
                    "debugging and application messages."
                )
            }
        )

    # ========================================================
    # 8. TODO / FIXME COMMENTS
    # ========================================================

    todo_matches = re.findall(
        r"\b(TODO|FIXME|HACK)\b",
        source_code,
        flags=re.IGNORECASE
    )

    if todo_matches:

        recommendations.append(
            {
                "severity": "LOW",
                "title": "Pending Code Tasks",
                "value": len(todo_matches),
                "why": (
                    "The source code contains TODO, FIXME, or HACK "
                    "comments indicating unfinished or temporary work."
                ),
                "solution": (
                    "Review these comments and complete or remove "
                    "the pending tasks."
                )
            }
        )

    # ========================================================
    # 9. VERY LONG LINES
    # ========================================================

    long_lines = [
        index + 1
        for index, line in enumerate(lines)
        if len(line) > 120
    ]

    if len(long_lines) >= 3:

        recommendations.append(
            {
                "severity": "LOW",
                "title": "Long Lines",
                "value": len(long_lines),
                "why": (
                    "Several lines are very long and may be "
                    "harder to read."
                ),
                "solution": (
                    "Break long expressions into multiple lines "
                    "and keep related operations easier to read."
                )
            }
        )

    # ========================================================
    # 10. BROAD EXCEPTION HANDLING
    # ========================================================

    broad_exceptions = []

    for node in ast.walk(tree):

        if isinstance(node, ast.ExceptHandler):

            if node.type is None:

                broad_exceptions.append(
                    node.lineno
                )

            elif isinstance(
                node.type,
                ast.Name
            ) and node.type.id == "Exception":

                broad_exceptions.append(
                    node.lineno
                )

    if broad_exceptions:

        recommendations.append(
            {
                "severity": "MEDIUM",
                "title": "Broad Error Handling",
                "value": len(broad_exceptions),
                "why": (
                    "The code catches very broad errors. "
                    "This can hide the real cause of a problem."
                ),
                "solution": (
                    "Catch specific exceptions when possible "
                    "and handle each error appropriately."
                )
            }
        )

    # ========================================================
    # 11. UNUSED IMPORTS - BASIC CHECK
    # ========================================================

    imported_names = []

    for node in ast.walk(tree):

        if isinstance(node, ast.Import):

            for alias in node.names:

                imported_names.append(
                    alias.asname or alias.name.split(".")[0]
                )

        elif isinstance(node, ast.ImportFrom):

            for alias in node.names:

                if alias.name != "*":

                    imported_names.append(
                        alias.asname or alias.name
                    )

    used_names = {
        node.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Name)
    }

    unused_imports = [
        name
        for name in imported_names
        if name not in used_names
    ]

    if unused_imports:

        recommendations.append(
            {
                "severity": "LOW",
                "title": "Possibly Unused Imports",
                "value": len(unused_imports),
                "why": (
                    "Some imported modules or names do not appear "
                    "to be used in the code."
                ),
                "solution": (
                    "Remove imports that are not required to keep "
                    "the code clean."
                )
            }
        )

    # ========================================================
    # 12. MANY GLOBAL VARIABLES
    # ========================================================

    global_assignments = []

    for node in tree.body:

        if isinstance(
            node,
            ast.Assign
        ):

            global_assignments.append(
                node
            )

        elif isinstance(
            node,
            ast.AnnAssign
        ):

            global_assignments.append(
                node
            )

    if len(global_assignments) >= 10:

        recommendations.append(
            {
                "severity": "LOW",
                "title": "Many Global Variables",
                "value": len(global_assignments),
                "why": (
                    "The module has many values defined outside "
                    "functions or classes."
                ),
                "solution": (
                    "Consider keeping related values inside "
                    "functions, classes, or configuration objects."
                )
            }
        )

    # ========================================================
    # SORT RECOMMENDATIONS
    # ========================================================

    severity_order = {
        "HIGH": 1,
        "MEDIUM": 2,
        "LOW": 3
    }

    recommendations.sort(
        key=lambda item: severity_order[
            item["severity"]
        ]
    )

    # ========================================================
    # IF NOTHING WAS FOUND
    # ========================================================

    if not recommendations:

        recommendations.append(
            {
                "severity": "GOOD",
                "title": "No Major Coding Problems Found",
                "value": "OK",
                "why": (
                    "The source-code checks did not find any "
                    "of the configured coding patterns."
                ),
                "solution": (
                    "Continue normal testing and code review."
                )
            }
        )

    # ========================================================
    # SUMMARY
    # ========================================================

    high_count = sum(
        1
        for item in recommendations
        if item["severity"] == "HIGH"
    )

    medium_count = sum(
        1
        for item in recommendations
        if item["severity"] == "MEDIUM"
    )

    low_count = sum(
        1
        for item in recommendations
        if item["severity"] == "LOW"
    )

    return {
        "problems": recommendations,
        "summary": {
            "total_lines": total_lines,
            "high": high_count,
            "medium": medium_count,
            "low": low_count
        }
    }