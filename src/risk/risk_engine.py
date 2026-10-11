# ============================================================
# SOFTWARE QUALITY RISK ENGINE
# ============================================================

#
# This module analyzes software quality metrics and identifies:
#
# 1. Detected risks
# 2. Why each risk matters
# 3. Recommended remediation
# 4. Priority actions
# 5. Code quality risk score
#
# It integrates with both static structural metrics and XGBoost predictions.
# ============================================================


# ============================================================
# RISK ANALYSIS FUNCTION
# ============================================================

def analyze_risks(
    metrics,
    ai_probability=0.0,
    ai_prediction="NON-DEFECTIVE"
):
    """
    Analyze extracted software metrics and AI defect predictions to return
    structured risk information and actionable remediation recommendations.
    """

    # --------------------------------------------------------
    # Read required metrics
    # --------------------------------------------------------

    complexity = metrics.get("v(g)", 0)
    branch_count = metrics.get("branchCount", 0)
    loc = metrics.get("loc", 0)
    halstead_volume = metrics.get("v", 0)
    comments = metrics.get("lOComment", 0)
    blank_lines = metrics.get("lOBlank", 0)

    # --------------------------------------------------------
    # Containers for detected risks and actions
    # --------------------------------------------------------

    detected_risks = []
    recommended_actions = []

    # ========================================================
    # 1. CYCLOMATIC COMPLEXITY
    # ========================================================

    if complexity >= 10:
        detected_risks.append(
            {
                "severity": "HIGH",
                "risk": "High Cyclomatic Complexity",
                "value": complexity,
                "unit": "",
                "why": (
                    "The module contains many independent execution "
                    "paths. This significantly increases testing difficulty and "
                    "makes logic errors and regression bugs harder to detect."
                ),
                "solution": (
                    "Split large functions into smaller single-purpose helpers, "
                    "reduce nested conditions, simplify control flow, and "
                    "add unit tests for important execution paths."
                )
            }
        )
        recommended_actions.append(
            {
                "priority": 1,
                "severity": "HIGH",
                "action": "Reduce cyclomatic complexity",
                "description": (
                    f"Refactor highly complex control-flow logic (CC = {complexity}) "
                    "into smaller, single-responsibility helper functions."
                )
            }
        )
    elif complexity >= 7:
        detected_risks.append(
            {
                "severity": "MEDIUM",
                "risk": "Moderate Cyclomatic Complexity",
                "value": complexity,
                "unit": "",
                "why": (
                    "The module has several execution paths, "
                    "which increases required testing and maintenance effort."
                ),
                "solution": (
                    "Consider simplifying control flow and "
                    "splitting complex functions into smaller units."
                )
            }
        )
        recommended_actions.append(
            {
                "priority": 1,
                "severity": "MEDIUM",
                "action": "Review cyclomatic complexity",
                "description": (
                    f"Simplify complex control-flow sections (CC = {complexity}) "
                    "and improve branch test coverage."
                )
            }
        )
    elif complexity >= 4:
        detected_risks.append(
            {
                "severity": "LOW",
                "risk": "Multi-Path Execution Flow",
                "value": complexity,
                "unit": "",
                "why": (
                    f"The module contains {complexity} distinct execution paths. "
                    "While within acceptable bounds, each path requires dedicated test coverage."
                ),
                "solution": (
                    "Ensure unit tests cover all true/false execution pathways and guard conditions."
                )
            }
        )
        recommended_actions.append(
            {
                "priority": 2,
                "severity": "LOW",
                "action": "Cover all execution paths",
                "description": (
                    f"Write unit tests verifying both success and edge branches for the {complexity} identified execution paths."
                )
            }
        )

    # ========================================================
    # 2. BRANCH COUNT
    # ========================================================

    if branch_count >= 10:
        detected_risks.append(
            {
                "severity": "HIGH",
                "risk": "High Branch Count",
                "value": branch_count,
                "unit": "",
                "why": (
                    "The module contains many decision points. "
                    "More branches create exponential execution paths and increase the chance of missed edge cases."
                ),
                "solution": (
                    "Reduce nested if/elif structures, separate decision logic into smaller functions, "
                    "simplify conditions, and create branch-specific tests."
                )
            }
        )
        recommended_actions.append(
            {
                "priority": 2,
                "severity": "HIGH",
                "action": "Reduce excessive branching",
                "description": (
                    f"Simplify nested conditions (branches = {branch_count}) using early returns or polymorphism."
                )
            }
        )
    elif branch_count >= 7:
        detected_risks.append(
            {
                "severity": "MEDIUM",
                "risk": "Moderate Branch Count",
                "value": branch_count,
                "unit": "",
                "why": (
                    "The module contains several decision points, increasing the number of paths that should be tested."
                ),
                "solution": (
                    "Simplify nested conditions and add tests covering important branches."
                )
            }
        )
        recommended_actions.append(
            {
                "priority": 2,
                "severity": "MEDIUM",
                "action": "Review branching logic",
                "description": (
                    "Simplify decision structures and ensure branch-specific testing."
                )
            }
        )
    elif branch_count >= 4:
        detected_risks.append(
            {
                "severity": "LOW",
                "risk": "Conditional Decision Branches",
                "value": branch_count,
                "unit": "",
                "why": (
                    f"Contains {branch_count} conditional decision points requiring validation for boundary edge cases."
                ),
                "solution": (
                    "Validate edge cases and boundary conditions for each decision predicate."
                )
            }
        )

    # ========================================================
    # 3. LINES OF CODE (MODULE SIZE)
    # ========================================================

    if loc >= 200:
        detected_risks.append(
            {
                "severity": "HIGH",
                "risk": "Large Module Size",
                "value": loc,
                "unit": "LOC",
                "why": (
                    "The module is large and may contain too many responsibilities, "
                    "making it harder to understand and maintain."
                ),
                "solution": (
                    "Split the module into smaller functions or classes and apply the single-responsibility principle."
                )
            }
        )
        recommended_actions.append(
            {
                "priority": 3,
                "severity": "HIGH",
                "action": "Break down large modules",
                "description": (
                    "Separate large responsibilities into smaller functions or modular components."
                )
            }
        )
    elif loc >= 100:
        detected_risks.append(
            {
                "severity": "MEDIUM",
                "risk": "Moderate Module Size",
                "value": loc,
                "unit": "LOC",
                "why": (
                    "The module is relatively large and may become harder to maintain as additional functionality is added."
                ),
                "solution": (
                    "Consider separating independent responsibilities into smaller functions or helper modules."
                )
            }
        )
        recommended_actions.append(
            {
                "priority": 3,
                "severity": "MEDIUM",
                "action": "Modularize code components",
                "description": (
                    "Separate independent responsibilities into smaller functions or utility modules."
                )
            }
        )
    elif loc >= 50:
        detected_risks.append(
            {
                "severity": "LOW",
                "risk": "Sizable Routine Scope",
                "value": loc,
                "unit": "LOC",
                "why": (
                    f"Routine length ({loc} LOC) warrants modular structure to ensure functions remain focused."
                ),
                "solution": (
                    "Keep routines concise and extract reusable sub-operations."
                )
            }
        )

    # ========================================================
    # 4. CODE DOCUMENTATION & COMMENTS
    # ========================================================

    if loc >= 10 and comments == 0:
        detected_risks.append(
            {
                "severity": "MEDIUM" if loc >= 30 else "LOW",
                "risk": "Missing Code Documentation",
                "value": 0,
                "unit": "comments",
                "why": (
                    "The source file contains 0 comments or docstrings. Undocumented code "
                    "increases cognitive load during code reviews and maintenance."
                ),
                "solution": (
                    "Add header docstrings and inline comments explaining function intent, parameters, and return types."
                )
            }
        )
        recommended_actions.append(
            {
                "priority": 2,
                "severity": "MEDIUM" if loc >= 30 else "LOW",
                "action": "Add inline documentation & comments",
                "description": (
                    "Document method signatures, parameters, expected return values, and non-trivial algorithms."
                )
            }
        )
    elif loc >= 35 and (comments / loc) < 0.08:
        comment_pct = round((comments / loc) * 100, 1)
        detected_risks.append(
            {
                "severity": "LOW",
                "risk": "Low Documentation Density",
                "value": f"{comment_pct}%",
                "unit": "",
                "why": (
                    f"Comment density is low ({comment_pct}%). Sparse documentation makes onboarding and maintenance error-prone."
                ),
                "solution": (
                    "Document public interfaces, non-obvious logic, and edge-case handling."
                )
            }
        )
        recommended_actions.append(
            {
                "priority": 4,
                "severity": "LOW",
                "action": "Improve comment density",
                "description": (
                    "Add comments to complex logic blocks and clarify tricky edge-case handling."
                )
            }
        )

    # ========================================================
    # 5. VERTICAL WHITESPACE & CODE FORMATTING
    # ========================================================

    if loc >= 18 and blank_lines == 0:
        detected_risks.append(
            {
                "severity": "LOW",
                "risk": "Dense Code Formatting",
                "value": 0,
                "unit": "blank lines",
                "why": (
                    "The code contains 0 blank lines to separate logic blocks or methods, which reduces visual readability."
                ),
                "solution": (
                    "Introduce vertical whitespace between function declarations and distinct logic sections."
                )
            }
        )
        recommended_actions.append(
            {
                "priority": 4,
                "severity": "LOW",
                "action": "Format code layout & spacing",
                "description": (
                    "Organize code into distinct visual paragraphs separated by blank lines according to standard style guides."
                )
            }
        )

    # ========================================================
    # 6. HALSTEAD VOLUME
    # ========================================================

    if halstead_volume >= 500:
        detected_risks.append(
            {
                "severity": "MEDIUM",
                "risk": "High Halstead Volume",
                "value": round(halstead_volume, 2),
                "unit": "",
                "why": (
                    "The implementation has relatively high structural and expression complexity."
                ),
                "solution": (
                    "Break complicated calculations into smaller functions and improve code readability."
                )
            }
        )
        recommended_actions.append(
            {
                "priority": 4,
                "severity": "MEDIUM",
                "action": "Simplify implementation",
                "description": (
                    "Break complicated expressions and calculations into smaller, readable components."
                )
            }
        )
    elif halstead_volume >= 250:
        detected_risks.append(
            {
                "severity": "LOW",
                "risk": "Moderate Halstead Volume",
                "value": round(halstead_volume, 2),
                "unit": "",
                "why": (
                    "The implementation contains moderate expression and operator density."
                ),
                "solution": (
                    "Consider simplifying complicated expressions and improving variable naming."
                )
            }
        )

    # ========================================================
    # 7. AI DEFECT MODEL SIGNALS
    # ========================================================

    if ai_probability >= 0.50 or ai_prediction == "DEFECTIVE":
        detected_risks.append(
            {
                "severity": "HIGH",
                "risk": "High AI Defect Probability",
                "value": f"{round(ai_probability * 100, 1)}%",
                "unit": "",
                "why": (
                    "The machine learning model identified metric patterns historically associated with defect occurrences in NASA KC1 systems."
                ),
                "solution": (
                    "Conduct rigorous peer review, write comprehensive test cases, and analyze edge-case inputs before deploying to production."
                )
            }
        )
        recommended_actions.append(
            {
                "priority": 1,
                "severity": "HIGH",
                "action": "Perform peer code review",
                "description": (
                    "Conduct a structured code walkthrough focusing on error handling, boundary conditions, and state validation."
                )
            }
        )
    elif ai_probability >= 0.25:
        detected_risks.append(
            {
                "severity": "MEDIUM",
                "risk": "Elevated Defect Likelihood",
                "value": f"{round(ai_probability * 100, 1)}%",
                "unit": "",
                "why": (
                    "The machine learning model detected an elevated defect vulnerability pattern based on its metric profile."
                ),
                "solution": (
                    "Ensure unit tests cover exception handling and boundary conditions."
                )
            }
        )
        recommended_actions.append(
            {
                "priority": 2,
                "severity": "MEDIUM",
                "action": "Strengthen edge-case testing",
                "description": (
                    "Add boundary-value test cases and verify exception handling across unexpected inputs."
                )
            }
        )

    # ========================================================
    # 8. PROACTIVE QUALITY ASSURANCE RECOMMENDATIONS
    # ========================================================

    if complexity >= 4 or branch_count >= 3:
        recommended_actions.append(
            {
                "priority": 3,
                "severity": "LOW",
                "action": "Increase test coverage",
                "description": (
                    f"Add unit and branch-specific tests to cover the {max(complexity, branch_count)} execution paths identified."
                )
            }
        )
    else:
        recommended_actions.append(
            {
                "priority": 3,
                "severity": "LOW",
                "action": "Maintain automated test suite",
                "description": (
                    "Establish unit tests for core routines to preserve low defect probability as code evolves."
                )
            }
        )

    recommended_actions.append(
        {
            "priority": 5,
            "severity": "LOW",
            "action": "Enforce static analysis in CI",
            "description": (
                "Integrate automated linters and type checkers into your CI pipeline to catch defects early."
            )
        }
    )

    recommended_actions.append(
        {
            "priority": 4,
            "severity": "LOW",
            "action": "Validate input boundaries",
            "description": (
                "Add defensive guards and validate argument bounds to prevent runtime exceptions."
            )
        }
    )

    # ========================================================
    # 9. COMPLEXITY SCORE
    # ========================================================

    if complexity >= 10:
        complexity_score = 1.0
    elif complexity >= 7:
        complexity_score = 0.7
    elif complexity >= 4:
        complexity_score = 0.4
    else:
        complexity_score = 0.1

    # ========================================================
    # 10. BRANCH SCORE
    # ========================================================

    if branch_count >= 10:
        branch_score = 1.0
    elif branch_count >= 7:
        branch_score = 0.7
    elif branch_count >= 4:
        branch_score = 0.4
    else:
        branch_score = 0.1

    # ========================================================
    # 11. LOC SCORE
    # ========================================================

    if loc >= 200:
        loc_score = 1.0
    elif loc >= 100:
        loc_score = 0.7
    elif loc >= 50:
        loc_score = 0.4
    else:
        loc_score = 0.1

    # ========================================================
    # 12. HALSTEAD VOLUME SCORE
    # ========================================================

    if halstead_volume >= 1000:
        halstead_score = 1.0
    elif halstead_volume >= 500:
        halstead_score = 0.7
    elif halstead_volume >= 300:
        halstead_score = 0.4
    else:
        halstead_score = 0.1

    # ========================================================
    # 13. CODE QUALITY RISK SCORE
    # ========================================================

    code_risk_score = (
        (complexity_score * 0.40)
        + (branch_score * 0.30)
        + (loc_score * 0.15)
        + (halstead_score * 0.15)
    )

    # ========================================================
    # REMOVE DUPLICATE ACTIONS
    # ========================================================

    unique_actions = {}
    for action in recommended_actions:
        key = action["action"]
        if key not in unique_actions:
            unique_actions[key] = action

    recommended_actions = list(unique_actions.values())

    # ========================================================
    # SORT ACTIONS BY PRIORITY
    # ========================================================

    recommended_actions.sort(
        key=lambda item: item["priority"]
    )

    # ========================================================
    # RETURN RESULT
    # ========================================================

    return {
        "detected_risks": detected_risks,
        "recommended_actions": recommended_actions,
        "code_risk_score": code_risk_score
    }


# ============================================================
# FINAL HYBRID RISK CALCULATION
# ============================================================

def calculate_final_risk(
    ai_probability,
    code_risk_score,
    complexity,
    branch_count
):
    """
    Combine AI defect probability and structural
    code-quality risk to determine the final risk level.
    """

    # --------------------------------------------------------
    # HYBRID RISK SCORE
    # --------------------------------------------------------

    hybrid_score = (
        (ai_probability * 0.60)
        + (code_risk_score * 0.40)
    )

    # --------------------------------------------------------
    # SEVERE STRUCTURAL COMPLEXITY
    # --------------------------------------------------------

    severe_complexity = (
        complexity >= 10
        and branch_count >= 8
    )

    # --------------------------------------------------------
    # FINAL RISK CLASSIFICATION
    # --------------------------------------------------------

    if severe_complexity:
        final_risk_level = "HIGH"
    elif ai_probability >= 0.70:
        final_risk_level = "HIGH"
    elif hybrid_score >= 0.50:
        final_risk_level = "HIGH"
    elif ai_probability >= 0.30:
        final_risk_level = "MEDIUM"
    elif hybrid_score >= 0.30:
        final_risk_level = "MEDIUM"
    elif code_risk_score >= 0.40:
        final_risk_level = "MEDIUM"
    else:
        final_risk_level = "LOW"

    return {
        "hybrid_score": hybrid_score,
        "severe_complexity": severe_complexity,
        "final_risk_level": final_risk_level
    }