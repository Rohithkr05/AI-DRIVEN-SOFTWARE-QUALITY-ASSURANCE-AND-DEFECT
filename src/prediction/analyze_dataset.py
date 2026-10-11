import os
import joblib
import pandas as pd


# ============================================================
# 1. LOAD TRAINED MODEL
# ============================================================

MODEL_PATH = os.path.abspath("models/xgboost_model.pkl")

print("Loading trained XGBoost model...")

model = joblib.load(MODEL_PATH)

print("Model loaded successfully!")


# ============================================================
# 2. LOAD KC1 DATASET
# ============================================================

DATA_PATH = os.path.abspath("data/raw/kc1.csv")

df = pd.read_csv(DATA_PATH)

print("\nKC1 dataset loaded.")
print("Total modules:", len(df))


# ============================================================
# 3. SEPARATE FEATURES
# ============================================================

X = df.drop("defects", axis=1)


# ============================================================
# 4. PREDICT ALL MODULES
# ============================================================

print("\nAnalyzing all software modules...")

probabilities = model.predict_proba(X)[:, 1]

threshold = 0.60

predictions = (probabilities >= threshold).astype(int)


# ============================================================
# 5. ADD RESULTS TO DATASET
# ============================================================

results = df.copy()

results["defect_probability"] = probabilities
results["prediction"] = predictions


# ============================================================
# 6. DETERMINE RISK LEVEL
# ============================================================

def get_risk_level(probability):

    if probability >= 0.70:
        return "HIGH"

    elif probability >= 0.40:
        return "MEDIUM"

    else:
        return "LOW"


results["risk_level"] = results["defect_probability"].apply(
    get_risk_level
)


# ============================================================
# 7. COUNT RISK LEVELS
# ============================================================

high_risk = (results["risk_level"] == "HIGH").sum()
medium_risk = (results["risk_level"] == "MEDIUM").sum()
low_risk = (results["risk_level"] == "LOW").sum()


# ============================================================
# 8. COUNT PREDICTED DEFECTIVE MODULES
# ============================================================

predicted_defective = (results["prediction"] == 1).sum()


# ============================================================
# 9. DISPLAY SUMMARY
# ============================================================

print("\n" + "=" * 60)
print("SOFTWARE QUALITY ASSURANCE & DEFECT INTELLIGENCE REPORT")
print("=" * 60)

print(f"\nTotal Modules        : {len(results)}")

print(f"Predicted Defective  : {predicted_defective}")

print("\nRisk Distribution:")
print(f"High Risk            : {high_risk}")
print(f"Medium Risk          : {medium_risk}")
print(f"Low Risk             : {low_risk}")


# ============================================================
# 10. SHOW TOP 10 HIGH-RISK MODULES
# ============================================================

print("\n" + "-" * 60)
print("TOP 10 HIGH-RISK MODULES")
print("-" * 60)

top_risk = results.sort_values(
    "defect_probability",
    ascending=False
).head(10)


for index, row in top_risk.iterrows():

    print(
        f"Module {index + 1}: "
        f"Risk = {row['defect_probability']:.2%} "
        f"({row['risk_level']})"
    )


# ============================================================
# 11. SAVE ANALYSIS RESULTS
# ============================================================

OUTPUT_PATH = os.path.abspath(
    "data/processed/quality_analysis.csv"
)

os.makedirs(
    os.path.dirname(OUTPUT_PATH),
    exist_ok=True
)

results.to_csv(
    OUTPUT_PATH,
    index=False
)

print("\n" + "=" * 60)
print("Analysis saved successfully!")
print("=" * 60)

print("\nOutput file:")
print(OUTPUT_PATH)