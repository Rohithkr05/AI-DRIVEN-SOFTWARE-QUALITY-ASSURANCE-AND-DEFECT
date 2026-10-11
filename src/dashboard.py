import os
import sys
from pathlib import Path

# ============================================================
# PROJECT ROOT
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ============================================================
# THIRD-PARTY IMPORTS
# ============================================================

import joblib
import pandas as pd
import streamlit as st


# ============================================================
# PROJECT IMPORTS
# ============================================================

from src.analysis.metric_extractor import extract_metrics

from src.risk.risk_engine import (
    analyze_risks,
    calculate_final_risk
)

from src.recommendations.code_recommendation import (
    analyze_source_code
)

from src.recommendations.java_recommendation import (
    analyze_java_source_code
)


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="AI-Driven Software Quality Assurance and Defect Intelligence Platform",
    page_icon="🤖",
    layout="wide"
)


# ============================================================
# CUSTOM CSS
# ============================================================

st.markdown(
    """
    <style>

    .main-title {
        font-size: 42px;
        font-weight: 700;
        margin-bottom: 5px;
    }

    .subtitle {
        font-size: 18px;
        color: #666;
        margin-bottom: 25px;
    }

    .section-title {
        font-size: 28px;
        font-weight: 650;
        margin-top: 25px;
    }

    .language-box {
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #ddd;
        margin-bottom: 20px;
    }

    .risk-high {
        padding: 20px;
        border-radius: 12px;
        border: 2px solid #ff4b4b;
        background-color: #fff5f5;
    }

    .risk-medium {
        padding: 20px;
        border-radius: 12px;
        border: 2px solid #ffa500;
        background-color: #fffaf0;
    }

    .risk-low {
        padding: 20px;
        border-radius: 12px;
        border: 2px solid #21c354;
        background-color: #f3fff5;
    }

    .recommendation-box {
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #ddd;
        margin-bottom: 12px;
    }

    </style>
    """,
    unsafe_allow_html=True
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
# LOAD KC1 ANALYSIS DATA
# ============================================================

try:

    df = pd.read_csv(DATA_PATH)

except Exception as error:

    st.error(
        f"Unable to load KC1 analysis dataset: {error}"
    )

    st.stop()


# ============================================================
# HEADER
# ============================================================

st.markdown(
    '<div class="main-title">🤖 AI-Driven Software Quality Assurance and Defect Intelligence Platform</div>',
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="subtitle">
    AI-driven software quality assurance, defect prediction,
    risk assessment, and automated quality intelligence.
    </div>
    """,
    unsafe_allow_html=True
)


# ============================================================
# LANGUAGE SELECTION
# ============================================================

st.header("🌐 Select Programming Language")

st.write(
    "Choose the programming language of the source code "
    "you want to analyze."
)

language = st.selectbox(
    "Programming Language",
    [
        "Python",
        "Java",
        "C"
    ]
)


# ============================================================
# LANGUAGE INFORMATION
# ============================================================

if language == "Python":

    st.success(
        "🐍 Python analysis is fully supported."
    )

    allowed_extensions = ["py"]
    upload_label = "Upload Python Source Code"

elif language == "Java":

    st.info(
        "☕ Java analysis is supported. "
        "Java code is converted into KC1-compatible "
        "software metrics before prediction."
    )

    allowed_extensions = ["java"]
    upload_label = "Upload Java Source Code"

else:

    st.warning(
        "⚙️ C analysis will be enabled in Phase 4."
    )

    allowed_extensions = ["c"]
    upload_label = "Upload C Source Code"


# ============================================================
# ANALYZE SOFTWARE
# ============================================================

st.header("📁 Analyze Your Software")

st.write(
    "Upload your source code and the platform will analyze "
    "software metrics and estimate quality risk."
)


uploaded_file = st.file_uploader(
    upload_label,
    type=allowed_extensions,
    help=f"Upload a {language} source-code file."
)


# ============================================================
# UPLOADED FILE
# ============================================================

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

    with open(
        uploaded_path,
        "wb"
    ) as file:

        file.write(
            uploaded_file.getbuffer()
        )


    # ========================================================
    # ANALYZE BUTTON
    # ========================================================

    if st.button(
        "🔍 Analyze Software",
        type="primary",
        use_container_width=True
    ):

        try:

            with st.spinner(
                f"Analyzing your {language} source code..."
            ):

                # =================================================
                # METRIC EXTRACTION
                # =================================================

                if language == "Python":

                    metrics = extract_metrics(
                        uploaded_path
                    )

                elif language == "Java":

                    from src.analysis.java_metric_extractor import (
                        extract_java_metrics
                    )

                    metrics = extract_java_metrics(
                        uploaded_path
                    )

                else:

                    st.warning(
                        "C metric extraction will be implemented "
                        "in Phase 4."
                    )

                    st.stop()


                # =================================================
                # SOURCE-CODE RECOMMENDATIONS
                # =================================================

                if language == "Python":

                    source_analysis = analyze_source_code(
                        uploaded_path
                    )

                elif language == "Java":

                    source_analysis = analyze_java_source_code(
                        uploaded_path
                    )

                else:

                    source_analysis = {
                        "problems": [],
                        "summary": {
                            "high": 0,
                            "medium": 0,
                            "low": 0
                        }
                    }


                source_problems = (
                    source_analysis.get(
                        "problems",
                        []
                    )
                )

                source_summary = (
                    source_analysis.get(
                        "summary",
                        {
                            "high": 0,
                            "medium": 0,
                            "low": 0
                        }
                    )
                )


                # =================================================
                # CREATE FEATURE DATAFRAME
                # =================================================

                X = pd.DataFrame(
                    [metrics]
                )


                # =================================================
                # LOAD XGBOOST MODEL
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

                ai_probability = float(
                    model.predict_proba(X)[0][1]
                )


                # =================================================
                # AI PREDICTION CLASS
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
                # EXISTING RISK ENGINE
                # =================================================

                risk_analysis = analyze_risks(
                    metrics
                )

                detected_risks = (
                    risk_analysis["detected_risks"]
                )

                recommended_actions = (
                    risk_analysis["recommended_actions"]
                )

                code_risk_score = float(
                    risk_analysis["code_risk_score"]
                )


                # =================================================
                # HYBRID RISK
                # =================================================

                final_risk_analysis = calculate_final_risk(
                    ai_probability,
                    code_risk_score,
                    complexity,
                    branch_count
                )

                hybrid_score = float(
                    final_risk_analysis["hybrid_score"]
                )

                severe_complexity = (
                    final_risk_analysis["severe_complexity"]
                )

                final_risk_level = (
                    final_risk_analysis["final_risk_level"]
                )


        except Exception as error:

            st.error(
                f"Unable to analyze the uploaded file: {error}"
            )

            st.stop()


        # ========================================================
        # SOFTWARE QUALITY REPORT
        # ========================================================

        st.divider()

        st.header("📊 Software Quality Report")

        st.write(
            f"**Language:** {language}"
        )

        st.write(
            f"**Analyzed file:** `{uploaded_file.name}`"
        )


        # ========================================================
        # OVERALL RESULT
        # ========================================================

        st.subheader("🚦 Overall Result")


        if final_risk_level == "HIGH":

            st.error(
                f"""
                🔴 **HIGH RISK**

                **Overall Risk Score: {hybrid_score:.2%}**

                This code has important quality problems.
                Fix the main problems before adding major
                new features.
                """
            )


        elif final_risk_level == "MEDIUM":

            st.warning(
                f"""
                🟠 **MEDIUM RISK**

                **Overall Risk Score: {hybrid_score:.2%}**

                This code has some quality problems.
                Review and improve the important areas
                before making major changes.
                """
            )


        else:

            st.success(
                f"""
                🟢 **LOW RISK**

                **Overall Risk Score: {hybrid_score:.2%}**

                This code currently shows relatively low
                risk. Continue normal testing and monitoring.
                """
            )


        # ========================================================
        # QUICK OVERVIEW
        # ========================================================

        st.subheader("🎯 Quick Overview")

        overview_col1, overview_col2, overview_col3 = (
            st.columns(3)
        )


        with overview_col1:

            st.metric(
                "🤖 AI Defect Chance",
                f"{ai_probability:.2%}"
            )

            if ai_probability >= 0.70:

                st.error(
                    "🔴 High chance of defects."
                )

            elif ai_probability >= 0.40:

                st.warning(
                    "🟠 Medium chance of defects."
                )

            else:

                st.success(
                    "🟢 Low chance of defects."
                )


        with overview_col2:

            st.metric(
                "🧠 Code Quality Risk",
                f"{code_risk_score:.2%}"
            )

            if code_risk_score >= 0.70:

                st.error(
                    "🔴 The code structure has serious problems."
                )

            elif code_risk_score >= 0.40:

                st.warning(
                    "🟠 The code structure needs improvement."
                )

            else:

                st.success(
                    "🟢 The code structure looks manageable."
                )


        with overview_col3:

            st.metric(
                "🎯 Overall Risk",
                final_risk_level
            )

            if final_risk_level == "HIGH":

                st.error(
                    "🔴 Action should be taken soon."
                )

            elif final_risk_level == "MEDIUM":

                st.warning(
                    "🟠 Review and improve the code."
                )

            else:

                st.success(
                    "🟢 Continue normal testing."
                )


        # ========================================================
        # AI PREDICTION
        # ========================================================

        prediction_text = (
            "DEFECTIVE"
            if ai_prediction == 1
            else "NON-DEFECTIVE"
        )

        st.write(
            f"🤖 **AI Prediction:** `{prediction_text}`"
        )


        # ========================================================
        # LANGUAGE INFORMATION
        # ========================================================

        if language == "Python":

            st.info(
                "🐍 Python source code was analyzed using "
                "Python software metrics and the trained XGBoost model."
            )

        elif language == "Java":

            st.info(
                "☕ Java source code was converted into "
                "KC1-compatible software metrics and analyzed "
                "using the existing XGBoost model."
            )


        # ========================================================
        # WHY AI AND CODE RESULTS DIFFER
        # ========================================================

        with st.expander(
            "🔎 Why are the AI result and code result different?"
        ):

            st.markdown(
                f"""
                **🤖 AI result**

                The AI model looks at patterns learned from
                the KC1 software dataset.

                It estimates a **{ai_probability:.2%}**
                chance that the code may contain defects.


                **🧠 Code result**

                The code-quality analysis looks directly at
                the uploaded source code.

                It found a **{code_risk_score:.2%}**
                structural risk.


                **📌 Your code has**

                - **{complexity}** code-complexity points
                - **{branch_count}** decision points
                - **{loc}** lines of code


                **🎯 Final result**

                The system combines the AI prediction with
                the code-quality result to produce the final
                **{final_risk_level} RISK** assessment.
                """
            )


        # ========================================================
        # UNDERSTANDING YOUR CODE
        # ========================================================

        st.subheader("📐 Understanding Your Code")

        st.write(
            "These numbers help explain why your code "
            "received its risk score."
        )

        metric_col1, metric_col2, metric_col3, metric_col4 = (
            st.columns(4)
        )


        with metric_col1:

            st.metric(
                "📄 Code Size",
                f"{loc} lines"
            )

            st.caption(
                "Number of lines in this file."
            )


        with metric_col2:

            st.metric(
                "🔀 Code Complexity",
                complexity
            )

            st.caption(
                "Shows how many different paths "
                "the code can take."
            )


        with metric_col3:

            st.metric(
                "🔀 Decision Points",
                branch_count
            )

            st.caption(
                "Places where the code makes decisions."
            )


        with metric_col4:

            st.metric(
                "🧩 Code Complexity & Size",
                f"{halstead_volume:.2f}"
            )

            st.caption(
                "Shows how large and complicated "
                "the code structure is."
            )


        # ========================================================
        # RISK SCORE INDICATORS
        # ========================================================

        st.subheader("📊 Risk Score Indicators")

        st.write(
            "These scores show how the AI prediction and "
            "code-quality checks contribute to the final result."
        )

        score_col1, score_col2, score_col3 = (
            st.columns(3)
        )


        with score_col1:

            st.write("**🤖 AI Defect Chance**")

            st.metric(
                "AI Score",
                f"{ai_probability:.2%}"
            )

            st.progress(
                min(ai_probability, 1.0)
            )


        with score_col2:

            st.write("**🧠 Code Quality Risk**")

            st.metric(
                "Code Score",
                f"{code_risk_score:.2%}"
            )

            st.progress(
                min(code_risk_score, 1.0)
            )


        with score_col3:

            st.write("**🎯 Overall Risk Score**")

            st.metric(
                "Final Score",
                f"{hybrid_score:.2%}"
            )

            st.progress(
                min(hybrid_score, 1.0)
            )


        # ========================================================
        # WHAT NEEDS ATTENTION
        # ========================================================

        st.subheader("🎯 What Needs Attention?")


        if complexity >= 20:

            primary_concern = "🔀 Too Many Decisions"

        elif branch_count >= 15:

            primary_concern = "🔀 Too Many Decisions"

        elif code_risk_score >= 0.70:

            primary_concern = "🧠 Code Structure"

        else:

            primary_concern = "📋 General Quality"


        if final_risk_level == "HIGH":

            recommended_response = "Refactor + Test"

        elif final_risk_level == "MEDIUM":

            recommended_response = "Review + Test"

        else:

            recommended_response = "Monitor"


        priority_col1, priority_col2, priority_col3 = (
            st.columns(3)
        )


        with priority_col1:

            st.metric(
                "Main Concern",
                primary_concern
            )


        with priority_col2:

            st.metric(
                "What To Do",
                recommended_response
            )


        with priority_col3:

            st.metric(
                "⚠️ Very Complex?",
                "YES"
                if severe_complexity
                else "NO"
            )


        # ========================================================
        # SOURCE-CODE RECOMMENDATIONS
        # ========================================================

        st.subheader(
            f"💻 {language} Source-Code Recommendations"
        )

        st.write(
            "These recommendations are generated from "
            "patterns detected directly in the uploaded "
            f"{language} source code."
        )


        # ========================================================
        # RECOMMENDATION SUMMARY
        # ========================================================

        source_col1, source_col2, source_col3 = (
            st.columns(3)
        )


        with source_col1:

            st.metric(
                "🔴 High",
                source_summary.get(
                    "high",
                    0
                )
            )


        with source_col2:

            st.metric(
                "🟠 Medium",
                source_summary.get(
                    "medium",
                    0
                )
            )


        with source_col3:

            st.metric(
                "🟡 Low",
                source_summary.get(
                    "low",
                    0
                )
            )


        # ========================================================
        # SHOW SOURCE-CODE PROBLEMS
        # ========================================================

        if source_problems:

            for index, problem in enumerate(
                source_problems,
                start=1
            ):

                severity = problem.get(
                    "severity",
                    "LOW"
                )


                if severity == "HIGH":

                    icon = "🔴"

                elif severity == "MEDIUM":

                    icon = "🟠"

                elif severity == "LOW":

                    icon = "🟡"

                else:

                    icon = "🟢"


                title = problem.get(
                    "title",
                    "Code Quality Issue"
                )

                value = problem.get(
                    "value",
                    "Detected"
                )

                why = problem.get(
                    "why",
                    "This pattern may affect code quality."
                )

                solution = problem.get(
                    "solution",
                    "Review and improve this part of the code."
                )


                with st.expander(
                    f"{icon} {title}"
                ):

                    st.write(
                        f"**Found in your code:** `{value}`"
                    )

                    st.write(
                        f"**Why this matters:** {why}"
                    )

                    st.success(
                        f"💡 **What you can do:** {solution}"
                    )


        else:

            st.success(
                f"🟢 No specific {language} source-code "
                "problems were detected."
            )


        # ========================================================
        # CODE QUALITY SUMMARY
        # ========================================================

        st.subheader("🧠 Code Quality Summary")


        if code_risk_score >= 0.70:

            st.error(
                """
                🔴 **High Code Quality Risk**

                Several measurements show that this code
                may become difficult to test, understand,
                or maintain.
                """
            )


        elif code_risk_score >= 0.40:

            st.warning(
                """
                🟠 **Medium Code Quality Risk**

                Some measurements show areas that should
                be reviewed.
                """
            )


        else:

            st.success(
                """
                🟢 **Low Code Quality Risk**

                The code currently shows manageable
                structural complexity.
                """
            )


        # ========================================================
        # QUALITY CHECKS
        # ========================================================

        st.subheader("🚨 Quality Checks")


        if detected_risks:

            for index, risk in enumerate(
                detected_risks,
                start=1
            ):

                severity = risk["severity"]


                if severity == "HIGH":

                    icon = "🔴"

                elif severity == "MEDIUM":

                    icon = "🟠"

                else:

                    icon = "🟡"


                with st.expander(
                    f"{icon} {risk['risk']}"
                ):

                    st.write(
                        f"**Measured Value:** `{risk['value']}`"
                    )

                    st.write(
                        f"**Why this matters:** {risk['why']}"
                    )

                    st.info(
                        f"💡 **How to improve it:** "
                        f"{risk['solution']}"
                    )


        else:

            st.success(
                "🟢 No major quality problems were "
                "detected by the configured quality checks."
            )


        # ========================================================
        # RISK ENGINE RECOMMENDED ACTIONS
        # ========================================================

        st.subheader(
            "🛠 Recommended Improvements"
        )


        if recommended_actions:

            for action in recommended_actions:

                priority = action["priority"]

                severity = action["severity"]

                action_name = action["action"]

                description = action["description"]


                if severity == "HIGH":

                    priority_icon = "🔴"

                elif severity == "MEDIUM":

                    priority_icon = "🟠"

                else:

                    priority_icon = "🟡"


                st.write(
                    f"**{priority_icon} Step {priority} — "
                    f"{action_name}**"
                )

                st.caption(
                    description
                )

                st.divider()


        else:

            st.success(
                "🟢 No immediate improvements are required."
            )


        # ========================================================
        # AI RECOMMENDATION
        # ========================================================

        st.subheader(
            "💡 AI Recommendation"
        )


        if final_risk_level == "HIGH":

            st.error(
                """
                🔴 **Give this code attention first.**

                Review the complicated parts, simplify
                the decision-making logic, and add tests
                before continuing with major changes.
                """
            )


        elif final_risk_level == "MEDIUM":

            st.warning(
                """
                🟠 **Review this code before making major changes.**

                Focus on the areas identified above and
                add tests where needed.
                """
            )


        else:

            st.success(
                """
                🟢 **This code currently looks manageable.**

                Continue normal testing and code review.
                """
            )


        # ========================================================
        # TECHNICAL DETAILS
        # ========================================================

        with st.expander(
            "🔎 View Technical Details"
        ):

            detail_col1, detail_col2 = (
                st.columns(2)
            )


            with detail_col1:

                st.write(
                    f"**XGBoost Defect Probability:** "
                    f"{ai_probability:.2%}"
                )

                st.write(
                    f"**Code Quality Risk:** "
                    f"{code_risk_score:.2%}"
                )

                st.write(
                    f"**Hybrid Risk Score:** "
                    f"{hybrid_score:.2%}"
                )

                st.write(
                    f"**Final Risk Level:** "
                    f"{final_risk_level}"
                )

                st.write(
                    f"**Severe Complexity:** "
                    f"{'YES' if severe_complexity else 'NO'}"
                )


            with detail_col2:

                st.write(
                    f"**Programming Language:** "
                    f"{language}"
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

        with st.expander(
            "📖 What Do These Numbers Mean?"
        ):

            metric_info = pd.DataFrame(
                {
                    "Metric": [
                        "Lines of Code",
                        "Code Complexity",
                        "Decision Points",
                        "Total Operators",
                        "Total Operands",
                        "Code Complexity & Size"
                    ],

                    "Value": [
                        metrics["loc"],
                        metrics["v(g)"],
                        metrics["branchCount"],
                        metrics["total_Op"],
                        metrics["total_Opnd"],
                        metrics["v"]
                    ],

                    "Simple Explanation": [
                        "Number of lines in the source code.",

                        "Shows how many different paths "
                        "the program can take.",

                        "Shows how many places the code "
                        "makes decisions.",

                        "Number of operations found in "
                        "the source code.",

                        "Numbers, names, and other values "
                        "used by the code.",

                        "Shows how large and complicated "
                        "the code structure is."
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
# AI MODEL & KC1 DATASET
# ============================================================

st.header(
    "📊 AI Model & KC1 Dataset"
)

st.write(
    "This section shows how the AI model performs across "
    "the KC1 software dataset used to train and evaluate it."
)

st.info(
    "The KC1 dataset contains 2,109 software modules. "
    "The information below shows the risk predictions "
    "generated by the trained XGBoost model."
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

col1, col2, col3, col4 = (
    st.columns(4)
)


with col1:

    st.metric(
        "📦 Software Modules",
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
        "⚠️ Predicted Defective",
        predicted_defective
    )


# ============================================================
# RISK DISTRIBUTION
# ============================================================

st.subheader(
    "📈 Risk Distribution"
)

st.write(
    "This chart shows how many KC1 modules fall into "
    "each risk category."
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
    "🚨 Modules With Highest Risk"
)

st.write(
    "These modules have the highest AI-predicted chance "
    "of containing defects."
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
    "🔎 Explore a KC1 Module"
)

st.write(
    "Choose a module number to see what the AI model "
    "predicted for that module."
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


# ============================================================
# MODULE RESULT
# ============================================================

st.write(
    f"### KC1 Module {module_number}"
)

module_col1, module_col2, module_col3 = (
    st.columns(3)
)


with module_col1:

    st.metric(
        "🤖 Defect Chance",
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
    "💡 What Does This Mean?"
)


if kc1_risk_level == "HIGH":

    st.error(
        """
        🔴 **HIGH RISK**

        This module has a high predicted risk.
        Give it priority for code review and testing.
        """
    )


elif kc1_risk_level == "MEDIUM":

    st.warning(
        """
        🟠 **MEDIUM RISK**

        This module has some predicted risk.
        Review the code and add tests where needed.
        """
    )


else:

    st.success(
        """
        🟢 **LOW RISK**

        This module currently has a low predicted risk.
        Continue normal testing and monitoring.
        """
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