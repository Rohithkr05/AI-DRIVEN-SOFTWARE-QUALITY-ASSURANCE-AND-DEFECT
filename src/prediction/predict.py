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
print("Model type:", type(model))


# ============================================================
# 2. LOAD KC1 DATASET
# ============================================================

DATA_PATH = os.path.abspath("data/raw/kc1.csv")

df = pd.read_csv(DATA_PATH)

print("\nKC1 dataset loaded.")
print("Dataset shape:", df.shape)


# ============================================================
# 3. SELECT ONE REAL SOFTWARE MODULE
# ============================================================

# Take the first module from the dataset
sample = df.drop("defects", axis=1).iloc[[0]]

actual_defect = df["defects"].iloc[0]


# ============================================================
# 4. PREDICT DEFECT PROBABILITY
# ============================================================

probability = model.predict_proba(sample)[0][1]


# ============================================================
# 5. APPLY OUR SELECTED THRESHOLD
# ============================================================

threshold = 0.60

prediction = int(probability >= threshold)


# ============================================================
# 6. DETERMINE RISK LEVEL
# ============================================================

if probability >= 0.70:
    risk = "HIGH"

elif probability >= 0.40:
    risk = "MEDIUM"

else:
    risk = "LOW"


# ============================================================
# 7. GENERATE RECOMMENDATION
# ============================================================

if risk == "HIGH":

    recommendation = (
        "Prioritize this module for code review, "
        "additional testing, and refactoring."
    )

elif risk == "MEDIUM":

    recommendation = (
        "Consider additional testing and review "
        "of the module's complexity."
    )

else:

    recommendation = (
        "Module currently shows relatively low "
        "defect risk. Continue normal testing."
    )


# ============================================================
# 8. DISPLAY RESULT
# ============================================================

print("\n" + "=" * 60)
print("AI-DRIVEN SOFTWARE QUALITY ASSURANCE & DEFECT INTELLIGENCE")
print("=" * 60)

print("\nModule analyzed: KC1 Module 1")

print(f"Actual Dataset Label : {actual_defect}")
print(f"Defect Probability   : {probability:.2%}")

if prediction == 1:
    print("AI Prediction        : DEFECTIVE")
else:
    print("AI Prediction        : NON-DEFECTIVE")

print(f"Risk Level           : {risk}")

print("\nRecommendation:")
print(recommendation)

print("\n" + "=" * 60)
print("PREDICTION COMPLETED")
print("=" * 60)