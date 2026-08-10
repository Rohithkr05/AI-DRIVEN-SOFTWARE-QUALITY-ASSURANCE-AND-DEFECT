import sys
from pathlib import Path

import joblib
import pandas as pd

# Add project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from src.analysis.metric_extractor import extract_metrics

# ============================================================
# PATHS
# ============================================================

MODEL_PATH = Path("models/xgboost_model.pkl")


# ============================================================
# CHECK INPUT
# ============================================================

if len(sys.argv) != 2:
    print("Usage:")
    print("python src/prediction/predict_uploaded_file.py <python_file>")
    sys.exit(1)


source_file = Path(sys.argv[1])


# ============================================================
# LOAD MODEL
# ============================================================

print("\nLoading trained XGBoost model...")

if not MODEL_PATH.exists():
    print(f"ERROR: Model not found: {MODEL_PATH}")
    sys.exit(1)

model = joblib.load(MODEL_PATH)

print("Model loaded successfully!")
print(f"Model type: {type(model)}")


# ============================================================
# EXTRACT METRICS
# ============================================================

print("\nAnalyzing source code...")

try:
    metrics = extract_metrics(source_file)

except Exception as error:
    print(f"ERROR while analyzing source code: {error}")
    sys.exit(1)


# ============================================================
# CREATE FEATURE DATAFRAME
# ============================================================

X = pd.DataFrame([metrics])


# ============================================================
# MAKE PREDICTION
# ============================================================

probability = model.predict_proba(X)[0][1]

prediction = int(probability >= 0.60)


# ============================================================
# RISK LEVEL
# ============================================================

if probability >= 0.70:
    risk_level = "HIGH"

elif probability >= 0.40:
    risk_level = "MEDIUM"

else:
    risk_level = "LOW"


# ============================================================
# DISPLAY RESULT
# ============================================================

print("\n" + "=" * 60)
print("SOFTWARE QUALITY ASSESSMENT")
print("=" * 60)

print(f"\nSource File          : {source_file.name}")
print(f"Defect Probability  : {probability:.2%}")

if prediction == 1:
    print("AI Prediction       : DEFECTIVE")
else:
    print("AI Prediction       : NON-DEFECTIVE")

print(f"Risk Level          : {risk_level}")


# ============================================================
# RECOMMENDATION
# ============================================================

print("\nAI Recommendation:")

if risk_level == "HIGH":

    print(
        "This module has a high predicted defect risk. "
        "Prioritize code review, additional testing, "
        "and refactoring."
    )

elif risk_level == "MEDIUM":

    print(
        "This module has moderate predicted defect risk. "
        "Consider additional testing and reviewing "
        "complex sections of the code."
    )

else:

    print(
        "This module currently shows relatively low "
        "predicted defect risk. Continue normal testing "
        "and monitoring."
    )

print("\n" + "=" * 60)