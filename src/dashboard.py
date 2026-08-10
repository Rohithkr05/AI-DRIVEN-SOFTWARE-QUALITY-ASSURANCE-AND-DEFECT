import os
import sys
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st


# ============================================================
# PROJECT PATH
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))

from src.analysis.metric_extractor import extract_metrics


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="AI Software Quality Intelligence",
    page_icon="🤖",
    layout="wide"
)


# ============================================================
# PATHS
# ============================================================

DATA_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "quality_analysis.csv"
)

MODEL_PATH = (
    PROJECT_ROOT
    / "models"
    / "xgboost_model.pkl"
)


# ============================================================
# LOAD ANALYSIS DATA
# ============================================================

try:

    df = pd.read_csv(DATA_PATH)

except Exception as error:

    st.error(
        f"Unable to load KC1 analysis dataset: {error}"
    )

    st.stop()


# ============================================================
# TITLE
# ============================================================

st.title(
    "🤖 AI-Powered Software Quality Intelligence"
)

st.write(
    "AI-based software defect prediction and risk analysis "
    "using XGBoost."
)


# ============================================================
# SOURCE CODE ANALYSIS
# ============================================================

st.header(
    "📁 Analyze Your Software"
)

st.write(
    "Upload a Python source-code file and the AI system will "
    "automatically analyze its software metrics and estimate "
    "defect risk."
)


uploaded_file = st.file_uploader(
    "Upload Python Source Code",
    type=["py"],
    help="Upload a Python (.py) source-code file."
)


if uploaded_file is not None:

    st.success(
        f"File uploaded successfully: {uploaded_file.name}"
    )


    # ========================================================
    # SAVE UPLOADED FILE
    # ========================================================

    upload_directory = (
        PROJECT_ROOT
        / "data"
        / "uploads"
    )

    upload_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    uploaded_path = (
        upload_directory
        / uploaded_file.name
    )

    with open(uploaded_path, "wb") as file:

        file.write(
            uploaded_file.getbuffer()
        )


    # ========================================================
    # ANALYZE BUTTON
    # ========================================================

    if st.button(
        "🔍 Analyze Software",
        type="primary"
    ):

        try:

            with st.spinner(
                "Analyzing source code..."
            ):

                # =================================================
                # EXTRACT SOFTWARE METRICS
                # =================================================

                metrics = extract_metrics(
                    uploaded_path
                )


                # =================================================
                # CREATE FEATURE DATAFRAME
                # =================================================

                X = pd.DataFrame(
                    [metrics]
                )


                # =================================================
                # LOAD TRAINED XGBOOST MODEL
                # =================================================

                if not MODEL_PATH.exists():

                    st.error(
                        f"Model file not found: {MODEL_PATH}"
                    )

                    st.stop()


                model = joblib.load(
                    MODEL_PATH
                )


                # =================================================
                # XGBOOST PREDICTION
                # =================================================

                ai_probability = (
                    model.predict_proba(X)[0][1]
                )


                # =================================================
                # XGBOOST PREDICTION CLASS
                # =================================================

                ai_prediction = int(
                    ai_probability >= 0.60
                )


                # =================================================
                # CODE QUALITY METRICS
                # =================================================

                complexity = metrics["v(g)"]

                branch_count = metrics["branchCount"]

                loc = metrics["loc"]

                halstead_volume = metrics["v"]


                # =================================================
                # COMPLEXITY SCORE
                # =================================================

                if complexity >= 10:

                    complexity_score = 1.0

                elif complexity >= 7:

                    complexity_score = 0.7

                elif complexity >= 5:

                    complexity_score = 0.4

                else:

                    complexity_score = 0.1


                # =================================================
                # BRANCH SCORE
                # =================================================

                if branch_count >= 10:

                    branch_score = 1.0

                elif branch_count >= 7:

                    branch_score = 0.7

                elif branch_count >= 4:

                    branch_score = 0.4

                else:

                    branch_score = 0.1


                # =================================================
                # LOC SCORE
                # =================================================

                if loc >= 200:

                    loc_score = 1.0

                elif loc >= 100:

                    loc_score = 0.7

                elif loc >= 50:

                    loc_score = 0.4

                else:

                    loc_score = 0.1


                # =================================================
                # HALSTEAD VOLUME SCORE
                # =================================================

                if halstead_volume >= 1000:

                    halstead_score = 1.0

                elif halstead_volume >= 500:

                    halstead_score = 0.7

                elif halstead_volume >= 300:

                    halstead_score = 0.4

                else:

                    halstead_score = 0.1


                # =================================================
                # CODE QUALITY RISK SCORE
                # =================================================

                code_risk_score = (

                    (complexity_score * 0.40)

                    + (branch_score * 0.30)

                    + (loc_score * 0.15)

                    + (halstead_score * 0.15)

                )


                # =================================================
                # HYBRID RISK SCORE
                #
                # 60% XGBoost AI
                # 40% Code Quality
                # =================================================

                hybrid_score = (

                    (ai_probability * 0.60)

                    + (code_risk_score * 0.40)

                )


                # =================================================
                # SEVERE COMPLEXITY DETECTION
                # =================================================

                severe_complexity = (
                    complexity >= 10
                    and branch_count >= 8
                )


                # =================================================
                # FINAL RISK CLASSIFICATION
                # =================================================

                # HIGH
                # Severe structural complexity OR strong AI/hybrid risk

                if severe_complexity:

                    final_risk_level = "HIGH"

                elif ai_probability >= 0.70:

                    final_risk_level = "HIGH"

                elif hybrid_score >= 0.50:

                    final_risk_level = "HIGH"


                # MEDIUM
                # Moderate AI probability OR moderate structural risk

                elif ai_probability >= 0.30:

                    final_risk_level = "MEDIUM"

                elif hybrid_score >= 0.30:

                    final_risk_level = "MEDIUM"

                elif code_risk_score >= 0.40:

                    final_risk_level = "MEDIUM"


                # LOW

                else:

                    final_risk_level = "LOW"


        # ========================================================
        # ERROR HANDLING
        # ========================================================

        except Exception as error:

            st.error(
                f"Unable to analyze the uploaded file: {error}"
            )

            st.stop()


        # ========================================================
        # SOFTWARE QUALITY REPORT
        # ========================================================

        st.divider()

        st.subheader(
            "📊 Software Quality Report"
        )

        st.write(
            f"**Analyzed File:** `{uploaded_file.name}`"
        )


        # ========================================================
        # CODE METRICS
        # ========================================================

        st.markdown(
            "### 📐 Code Metrics"
        )


        metric_col1, metric_col2, metric_col3 = (
            st.columns(3)
        )


        with metric_col1:

            st.metric(
                "Lines of Code",
                metrics["loc"]
            )

            st.metric(
                "Cyclomatic Complexity",
                metrics["v(g)"]
            )


        with metric_col2:

            st.metric(
                "Branch Count",
                metrics["branchCount"]
            )

            st.metric(
                "Total Operators",
                metrics["total_Op"]
            )


        with metric_col3:

            st.metric(
                "Total Operands",
                metrics["total_Opnd"]
            )

            st.metric(
                "Halstead Volume",
                f"{metrics['v']:.2f}"
            )


        # ========================================================
        # AI ASSESSMENT
        # ========================================================

        st.markdown(
            "### 🤖 AI Assessment"
        )


        result_col1, result_col2, result_col3 = (
            st.columns(3)
        )


        with result_col1:

            st.metric(
                "XGBoost Defect Probability",
                f"{ai_probability:.2%}"
            )


        with result_col2:

            prediction_text = (

                "DEFECTIVE"

                if ai_prediction == 1

                else "NON-DEFECTIVE"

            )

            st.metric(
                "AI Prediction",
                prediction_text
            )


        with result_col3:

            st.metric(
                "Final Risk Level",
                final_risk_level
            )


        # ========================================================
        # CODE QUALITY RISK
        # ========================================================

        st.markdown(
            "### 🧠 Code Quality Risk Analysis"
        )


        if code_risk_score >= 0.70:

            st.error(
                "🔴 HIGH CODE QUALITY RISK — Multiple software "
                "metrics indicate significantly elevated complexity."
            )

        elif code_risk_score >= 0.40:

            st.warning(
                "🟠 MEDIUM CODE QUALITY RISK — The module shows "
                "moderate complexity indicators that should be reviewed."
            )

        else:

            st.success(
                "🟢 LOW CODE QUALITY RISK — The extracted software "
                "metrics indicate relatively manageable complexity."
            )


        # ========================================================
        # DETECTED RISKS
        # ========================================================

        st.markdown(
            "### 🚨 Detected Risks"
        )


        detected_risks = []


        # ========================================================
        # RISK 1 — CYCLOMATIC COMPLEXITY
        # ========================================================

        if complexity >= 10:

            detected_risks.append(
                {
                    "title": "High Cyclomatic Complexity",
                    "value": f"{complexity}",
                    "severity": "HIGH",
                    "why": (
                        "The module contains many possible execution "
                        "paths. This increases testing difficulty and "
                        "can make logic errors harder to detect."
                    ),
                    "solution": (
                        "Split large functions into smaller functions, "
                        "reduce nested conditions, simplify control flow, "
                        "and add unit tests for important execution paths."
                    )
                }
            )

        elif complexity >= 7:

            detected_risks.append(
                {
                    "title": "Moderate Cyclomatic Complexity",
                    "value": f"{complexity}",
                    "severity": "MEDIUM",
                    "why": (
                        "The module has a moderate number of execution "
                        "paths. Additional testing may be required to "
                        "cover important control-flow paths."
                    ),
                    "solution": (
                        "Consider simplifying complex conditions, "
                        "extracting helper functions, and adding tests "
                        "for major branches."
                    )
                }
            )


        # ========================================================
        # RISK 2 — BRANCH COUNT
        # ========================================================

        if branch_count >= 10:

            detected_risks.append(
                {
                    "title": "High Branch Count",
                    "value": f"{branch_count}",
                    "severity": "HIGH",
                    "why": (
                        "The module contains many decision points. "
                        "More branches create additional execution "
                        "paths and increase the chance of missed "
                        "edge cases."
                    ),
                    "solution": (
                        "Reduce nested if/elif structures, separate "
                        "decision logic into smaller functions, "
                        "simplify conditions, and create branch-specific tests."
                    )
                }
            )

        elif branch_count >= 7:

            detected_risks.append(
                {
                    "title": "Moderate Branch Count",
                    "value": f"{branch_count}",
                    "severity": "MEDIUM",
                    "why": (
                        "The module contains several decision points, "
                        "which increases the testing effort required."
                    ),
                    "solution": (
                        "Review complex conditional logic and consider "
                        "extracting decision-making code into smaller functions."
                    )
                }
            )


        # ========================================================
        # RISK 3 — LINES OF CODE
        # ========================================================

        if loc >= 200:

            detected_risks.append(
                {
                    "title": "Large Module Size",
                    "value": f"{loc} LOC",
                    "severity": "HIGH",
                    "why": (
                        "Large modules can become difficult to understand, "
                        "test, maintain, and modify safely."
                    ),
                    "solution": (
                        "Split the module into smaller functions or classes, "
                        "apply the single-responsibility principle, and "
                        "remove duplicated or unnecessary code."
                    )
                }
            )

        elif loc >= 100:

            detected_risks.append(
                {
                    "title": "Moderate Module Size",
                    "value": f"{loc} LOC",
                    "severity": "MEDIUM",
                    "why": (
                        "The module is relatively large and may become "
                        "harder to maintain as additional functionality is added."
                    ),
                    "solution": (
                        "Consider separating independent responsibilities "
                        "into smaller functions or modules."
                    )
                }
            )


        # ========================================================
        # RISK 4 — HALSTEAD VOLUME
        # ========================================================

        if halstead_volume >= 1000:

            detected_risks.append(
                {
                    "title": "Very High Halstead Volume",
                    "value": f"{halstead_volume:.2f}",
                    "severity": "HIGH",
                    "why": (
                        "The implementation contains a large amount of "
                        "operator and operand information, indicating "
                        "higher implementation complexity."
                    ),
                    "solution": (
                        "Simplify complicated expressions, break large "
                        "calculations into smaller functions, and reduce "
                        "unnecessary operators and operands."
                    )
                }
            )

        elif halstead_volume >= 500:

            detected_risks.append(
                {
                    "title": "High Halstead Volume",
                    "value": f"{halstead_volume:.2f}",
                    "severity": "MEDIUM",
                    "why": (
                        "The implementation has relatively high structural "
                        "and expression complexity."
                    ),
                    "solution": (
                        "Break complicated calculations into smaller "
                        "functions and improve code readability."
                    )
                }
            )


        # ========================================================
        # DISPLAY DETECTED RISKS
        # ========================================================

        if detected_risks:

            for index, risk in enumerate(
                detected_risks,
                start=1
            ):

                if risk["severity"] == "HIGH":

                    st.error(
                        f"🔴 Risk {index}: "
                        f"{risk['title']} — "
                        f"Value: {risk['value']}"
                    )

                else:

                    st.warning(
                        f"🟠 Risk {index}: "
                        f"{risk['title']} — "
                        f"Value: {risk['value']}"
                    )

                st.write(
                    f"**Why it matters:** "
                    f"{risk['why']}"
                )

                st.info(
                    f"💡 **Recommended Solution:** "
                    f"{risk['solution']}"
                )

        else:

            st.success(
                "🟢 No significant structural risks were "
                "detected from the configured quality thresholds."
            )


        # ========================================================
        # RECOMMENDED ACTIONS
        # ========================================================

        st.markdown(
            "### 🛠 Recommended Actions"
        )


        recommended_actions = []


        # ========================================================
        # PRIORITY 1 — COMPLEXITY
        # ========================================================

        if complexity >= 10:

            recommended_actions.append(
                (
                    "🔴 Priority 1",
                    "Reduce cyclomatic complexity",
                    (
                        "Refactor highly complex control-flow logic "
                        "into smaller and easier-to-test functions."
                    )
                )
            )


        # ========================================================
        # PRIORITY 2 — BRANCHING
        # ========================================================

        if branch_count >= 10:

            recommended_actions.append(
                (
                    "🔴 Priority 2",
                    "Reduce excessive branching",
                    (
                        "Simplify nested conditions and separate "
                        "decision logic into smaller components."
                    )
                )
            )


        # ========================================================
        # PRIORITY 3 — MODULE SIZE
        # ========================================================

        if loc >= 100:

            recommended_actions.append(
                (
                    "🟠 Priority 3",
                    "Break down large modules",
                    (
                        "Separate large responsibilities into smaller "
                        "functions or modules to improve maintainability."
                    )
                )
            )


        # ========================================================
        # PRIORITY 4 — HALSTEAD COMPLEXITY
        # ========================================================

        if halstead_volume >= 500:

            recommended_actions.append(
                (
                    "🟠 Priority 4",
                    "Simplify implementation",
                    (
                        "Break complicated expressions and calculations "
                        "into smaller, readable components."
                    )
                )
            )


        # ========================================================
        # PRIORITY 5 — TESTING
        # ========================================================

        if final_risk_level in ["HIGH", "MEDIUM"]:

            recommended_actions.append(
                (
                    "🟡 Priority 5",
                    "Increase test coverage",
                    (
                        "Add unit and branch-specific tests to cover "
                        "the additional execution paths identified "
                        "by the quality analysis."
                    )
                )
            )


        # ========================================================
        # DISPLAY ACTIONS
        # ========================================================

        if recommended_actions:

            for priority, action, explanation in recommended_actions:

                st.write(
                    f"**{priority} — {action}**"
                )

                st.write(
                    explanation
                )

                st.divider()

        else:

            st.success(
                "🟢 No immediate remediation actions are required. "
                "Continue normal testing and code-quality monitoring."
            )


        # ========================================================
        # FINAL RISK ANALYSIS
        # ========================================================

        st.markdown(
            "### 🚨 Final Risk Assessment"
        )


        if final_risk_level == "HIGH":

            st.error(
                "🔴 HIGH RISK — The combined assessment indicates "
                "that this module should receive priority for "
                "code review, additional testing, and refactoring."
            )

        elif final_risk_level == "MEDIUM":

            st.warning(
                "🟠 MEDIUM RISK — The combined assessment indicates "
                "that additional testing and code review should "
                "be considered."
            )

        else:

            st.success(
                "🟢 LOW RISK — The combined assessment indicates "
                "relatively low software quality risk. Continue "
                "normal testing and monitoring."
            )


        # ========================================================
        # AI RECOMMENDATION
        # ========================================================

        st.markdown(
            "### 💡 AI Recommendation"
        )


        if final_risk_level == "HIGH":

            st.error(
                "Prioritize this module for code review and "
                "additional testing. The code contains significant "
                "complexity or branching that may make defects "
                "harder to detect and maintain."
            )

        elif final_risk_level == "MEDIUM":

            st.warning(
                "Consider additional testing and code review, "
                "particularly around complex control-flow sections "
                "and modules with many branches."
            )

        else:

            st.success(
                "The module currently shows relatively low "
                "software-quality risk. Continue normal testing "
                "and monitoring."
            )


        # ========================================================
        # RISK DETAILS
        # ========================================================

        with st.expander(
            "🔎 View Risk Assessment Details"
        ):

            st.write(
                f"**XGBoost Defect Probability:** "
                f"{ai_probability:.2%}"
            )

            st.write(
                f"**Code Quality Risk Score:** "
                f"{code_risk_score:.2%}"
            )

            st.write(
                f"**Hybrid Risk Score:** "
                f"{hybrid_score:.2%}"
            )

            st.write(
                f"**Severe Complexity Condition:** "
                f"{'YES' if severe_complexity else 'NO'}"
            )

            st.write(
                f"**Cyclomatic Complexity:** "
                f"{complexity}"
            )

            st.write(
                f"**Branch Count:** "
                f"{branch_count}"
            )

            st.write(
                f"**Lines of Code:** "
                f"{loc}"
            )

            st.write(
                f"**Halstead Volume:** "
                f"{halstead_volume:.2f}"
            )


        # ========================================================
        # METRIC EXPLANATIONS
        # ========================================================

        st.markdown(
            "### 📖 What These Metrics Mean"
        )


        metric_info = pd.DataFrame(
            {
                "Metric": [

                    "Lines of Code",

                    "Cyclomatic Complexity",

                    "Branch Count",

                    "Total Operators",

                    "Total Operands",

                    "Halstead Volume"

                ],

                "Value": [

                    metrics["loc"],

                    metrics["v(g)"],

                    metrics["branchCount"],

                    metrics["total_Op"],

                    metrics["total_Opnd"],

                    metrics["v"]

                ],

                "Meaning": [

                    "Approximate size of the source code.",

                    "Measures the complexity of the "
                    "program's control flow.",

                    "Number of decision or branching "
                    "points in the code.",

                    "Number of operators detected "
                    "in the source code.",

                    "Number of operands detected "
                    "in the source code.",

                    "Measures the overall size and "
                    "complexity of the code."

                ]
            }
        )


        st.dataframe(
            metric_info,
            use_container_width=True,
            hide_index=True
        )


        # ========================================================
        # ALL EXTRACTED METRICS
        # ========================================================

        with st.expander(
            "🔍 View All Extracted Software Metrics"
        ):

            metrics_table = pd.DataFrame(
                {
                    "Metric": metrics.keys(),
                    "Value": metrics.values()
                }
            )

            st.dataframe(
                metrics_table,
                use_container_width=True,
                hide_index=True
            )


# ============================================================
# SEPARATOR
# ============================================================

st.divider()


# ============================================================
# MODEL & DATASET ANALYSIS
# ============================================================

st.header(
    "📊 Model & Dataset Analysis"
)

st.write(
    "This section shows analysis of the KC1 dataset used to "
    "develop and evaluate the software defect prediction model."
)

st.info(
    "The KC1 dataset contains 2,109 software modules. "
    "The information below describes the dataset and the "
    "risk predictions produced by our trained XGBoost model."
)


# ============================================================
# DATASET SUMMARY
# ============================================================

st.subheader(
    "📋 Dataset Summary"
)


total_modules = len(df)

high_risk = (
    df["risk_level"] == "HIGH"
).sum()

medium_risk = (
    df["risk_level"] == "MEDIUM"
).sum()

low_risk = (
    df["risk_level"] == "LOW"
).sum()

predicted_defective = (
    df["prediction"] == 1
).sum()


# ============================================================
# SUMMARY CARDS
# ============================================================

col1, col2, col3, col4 = st.columns(4)


with col1:

    st.metric(
        "Software Modules",
        total_modules
    )


with col2:

    st.metric(
        "🔴 High Risk",
        high_risk
    )


with col3:

    st.metric(
        "🟠 Medium Risk",
        medium_risk
    )


with col4:

    st.metric(
        "Predicted Defective",
        predicted_defective
    )


# ============================================================
# RISK DISTRIBUTION
# ============================================================

st.subheader(
    "📈 Predicted Risk Distribution"
)


risk_counts = pd.Series(
    {
        "High Risk": high_risk,
        "Medium Risk": medium_risk,
        "Low Risk": low_risk
    }
)


st.bar_chart(
    risk_counts
)


# ============================================================
# TOP HIGH-RISK MODULES
# ============================================================

st.subheader(
    "🚨 Highest-Risk KC1 Modules"
)

st.write(
    "These are the modules with the highest predicted "
    "defect probabilities in the KC1 dataset."
)


top_risk = (
    df.sort_values(
        "defect_probability",
        ascending=False
    )
    .head(10)
)


display_columns = [
    "defect_probability",
    "prediction",
    "risk_level"
]


table = top_risk[
    display_columns
].copy()


table.insert(
    0,
    "Module",
    top_risk.index + 1
)


table["defect_probability"] = (
    table["defect_probability"] * 100
).round(2)


table = table.rename(
    columns={
        "defect_probability": "Defect Risk (%)",
        "prediction": "Prediction",
        "risk_level": "Risk Level"
    }
)


st.dataframe(
    table,
    use_container_width=True,
    hide_index=True
)


# ============================================================
# KC1 MODULE LOOKUP
# ============================================================

st.subheader(
    "🔎 Explore KC1 Module"
)

st.write(
    "Select a module from the KC1 dataset to inspect "
    "its predicted defect risk."
)


module_number = st.number_input(
    "Select Module Number",
    min_value=1,
    max_value=len(df),
    value=1,
    step=1
)


module = df.iloc[
    module_number - 1
]


kc1_probability = module[
    "defect_probability"
]


prediction_text = (

    "DEFECTIVE"

    if module["prediction"] == 1

    else "NON-DEFECTIVE"

)


kc1_risk_level = module[
    "risk_level"
]


st.write(
    f"### KC1 Module {module_number}"
)


module_col1, module_col2, module_col3 = (
    st.columns(3)
)


with module_col1:

    st.metric(
        "Defect Probability",
        f"{kc1_probability:.2%}"
    )


with module_col2:

    st.metric(
        "AI Prediction",
        prediction_text
    )


with module_col3:

    st.metric(
        "Risk Level",
        kc1_risk_level
    )


# ============================================================
# MODULE RECOMMENDATION
# ============================================================

st.subheader(
    "💡 Model Recommendation"
)


if kc1_risk_level == "HIGH":

    st.error(
        "High predicted defect risk. This module should "
        "receive priority for code review, additional "
        "testing, and possible refactoring."
    )

elif kc1_risk_level == "MEDIUM":

    st.warning(
        "Moderate predicted defect risk. Consider "
        "additional testing and review of complex "
        "sections of the module."
    )

else:

    st.success(
        "Low predicted defect risk. Continue normal "
        "testing and monitoring."
    )


# ============================================================
# DATASET PREVIEW
# ============================================================

with st.expander(
    "📄 View KC1 Analysis Dataset"
):

    st.dataframe(
        df,
        use_container_width=True
    )