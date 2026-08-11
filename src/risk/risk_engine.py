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
# It does NOT modify or replace the XGBoost model.
# ============================================================


# ============================================================
# RISK ANALYSIS FUNCTION
# ============================================================

def analyze_risks(metrics):
    """
    Analyze extracted software metrics and return
    structured risk information.
    """

    # --------------------------------------------------------
    # Read required metrics
    # --------------------------------------------------------

    complexity = metrics.get("v(g)", 0)

    branch_count = metrics.get("branchCount", 0)

    loc = metrics.get("loc", 0)

    halstead_volume = metrics.get("v", 0)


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
                    "The module contains many possible execution "
                    "paths. This increases testing difficulty and "
                    "can make logic errors harder to detect."
                ),
                "solution": (
                    "Split large functions into smaller functions, "
                    "reduce nested conditions, simplify control "
                    "flow, and add unit tests for important "
                    "execution paths."
                )
            }
        )

        recommended_actions.append(
            {
                "priority": 1,
                "severity": "HIGH",
                "action": "Reduce cyclomatic complexity",
                "description": (
                    "Refactor highly complex control-flow logic "
                    "into smaller and easier-to-test functions."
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
                    "which can increase testing and maintenance "
                    "effort."
                ),
                "solution": (
                    "Consider simplifying control flow and "
                    "splitting complex functions into smaller "
                    "units."
                )
            }
        )

        recommended_actions.append(
            {
                "priority": 1,
                "severity": "MEDIUM",
                "action": "Review cyclomatic complexity",
                "description": (
                    "Simplify complex control-flow sections "
                    "and improve test coverage."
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
                    "More branches create additional execution "
                    "paths and increase the chance of missed "
                    "edge cases."
                ),
                "solution": (
                    "Reduce nested if/elif structures, separate "
                    "decision logic into smaller functions, "
                    "simplify conditions, and create "
                    "branch-specific tests."
                )
            }
        )

        recommended_actions.append(
            {
                "priority": 2,
                "severity": "HIGH",
                "action": "Reduce excessive branching",
                "description": (
                    "Simplify nested conditions and separate "
                    "decision logic into smaller components."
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
                    "The module contains several decision "
                    "points, increasing the number of paths "
                    "that should be tested."
                ),
                "solution": (
                    "Simplify nested conditions and add "
                    "tests covering important branches."
                )
            }
        )

        recommended_actions.append(
            {
                "priority": 2,
                "severity": "MEDIUM",
                "action": "Review branching logic",
                "description": (
                    "Simplify decision structures and improve "
                    "branch-specific testing."
                )
            }
        )


    # ========================================================
    # 3. LINES OF CODE
    # ========================================================

    if loc >= 200:

        detected_risks.append(
            {
                "severity": "HIGH",
                "risk": "Large Module Size",
                "value": loc,
                "unit": "LOC",
                "why": (
                    "The module is large and may contain too "
                    "many responsibilities, making it harder "
                    "to understand and maintain."
                ),
                "solution": (
                    "Split the module into smaller functions "
                    "or classes and apply the "
                    "single-responsibility principle."
                )
            }
        )

        recommended_actions.append(
            {
                "priority": 3,
                "severity": "HIGH",
                "action": "Break down large modules",
                "description": (
                    "Separate large responsibilities into "
                    "smaller functions or modules."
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
                    "The module is relatively large and may "
                    "become harder to maintain as additional "
                    "functionality is added."
                ),
                "solution": (
                    "Consider separating independent "
                    "responsibilities into smaller functions "
                    "or modules."
                )
            }
        )

        recommended_actions.append(
            {
                "priority": 3,
                "severity": "MEDIUM",
                "action": "Break down large modules",
                "description": (
                    "Separate independent responsibilities "
                    "into smaller functions or modules."
                )
            }
        )


    # ========================================================
    # 4. HALSTEAD VOLUME
    # ========================================================

    if halstead_volume >= 500:

        detected_risks.append(
            {
                "severity": "MEDIUM",
                "risk": "High Halstead Volume",
                "value": round(halstead_volume, 2),
                "unit": "",
                "why": (
                    "The implementation has relatively high "
                    "structural and expression complexity."
                ),
                "solution": (
                    "Break complicated calculations into "
                    "smaller functions and improve code "
                    "readability."
                )
            }
        )

        recommended_actions.append(
            {
                "priority": 4,
                "severity": "MEDIUM",
                "action": "Simplify implementation",
                "description": (
                    "Break complicated expressions and "
                    "calculations into smaller, readable "
                    "components."
                )
            }
        )

    elif halstead_volume >= 300:

        detected_risks.append(
            {
                "severity": "MEDIUM",
                "risk": "Moderate Halstead Volume",
                "value": round(halstead_volume, 2),
                "unit": "",
                "why": (
                    "The implementation contains a moderate "
                    "amount of structural and expression "
                    "complexity."
                ),
                "solution": (
                    "Consider simplifying complicated "
                    "expressions and improving readability."
                )
            }
        )

        recommended_actions.append(
            {
                "priority": 4,
                "severity": "MEDIUM",
                "action": "Simplify implementation",
                "description": (
                    "Simplify complicated expressions and "
                    "improve code readability."
                )
            }
        )


    # ========================================================
    # 5. TEST COVERAGE ACTION
    # ========================================================

    if complexity >= 7 or branch_count >= 7:

        recommended_actions.append(
            {
                "priority": 5,
                "severity": "LOW",
                "action": "Increase test coverage",
                "description": (
                    "Add unit and branch-specific tests to "
                    "cover the additional execution paths "
                    "identified by the quality analysis."
                )
            }
        )


    # ========================================================
    # 6. COMPLEXITY SCORE
    # ========================================================

    if complexity >= 10:

        complexity_score = 1.0

    elif complexity >= 7:

        complexity_score = 0.7

    elif complexity >= 5:

        complexity_score = 0.4

    else:

        complexity_score = 0.1


    # ========================================================
    # 7. BRANCH SCORE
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
    # 8. LOC SCORE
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
    # 9. HALSTEAD VOLUME SCORE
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
    # 10. CODE QUALITY RISK SCORE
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


    recommended_actions = list(
        unique_actions.values()
    )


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