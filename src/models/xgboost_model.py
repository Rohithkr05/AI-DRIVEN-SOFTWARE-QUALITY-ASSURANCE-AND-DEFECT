
import os
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix
from xgboost import XGBClassifier


# ============================================================
# 1. CONFIRM THIS IS THE FILE BEING EXECUTED
# ============================================================

print("\n" + "=" * 60)
print("🔥 CURRENT XGBOOST FILE IS RUNNING 🔥")
print("FILE:", os.path.abspath(__file__))
print("=" * 60)


# ============================================================
# 2. LOAD DATASET
# ============================================================

print("\nLoading dataset...")

df = pd.read_csv("data/raw/kc1.csv")

print("Dataset shape:", df.shape)


# ============================================================
# 3. FEATURES AND TARGET
# ============================================================

X = df.drop("defects", axis=1)
y = df["defects"].astype(int)

print("Features:", X.shape[1])
print("Target distribution:")
print(y.value_counts())


# ============================================================
# 4. TRAIN / TEST SPLIT
# ============================================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print("\nTraining samples:", len(X_train))
print("Testing samples:", len(X_test))


# ============================================================
# 5. CLASS IMBALANCE
# ============================================================

negative = (y_train == 0).sum()
positive = (y_train == 1).sum()

scale_pos_weight = negative / positive

print("\nNegative samples:", negative)
print("Positive samples:", positive)
print("Scale Pos Weight:", round(scale_pos_weight, 2))


# ============================================================
# 6. XGBOOST MODEL
# ============================================================

model = XGBClassifier(
    n_estimators=200,
    max_depth=5,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    scale_pos_weight=scale_pos_weight,
    eval_metric="logloss",
    random_state=42
)


# ============================================================
# 7. TRAIN MODEL
# ============================================================

print("\nTraining XGBoost...")

model.fit(X_train, y_train)

print("XGBoost training completed!")


# ============================================================
# 8. SAVE MODEL
# ============================================================

model_path = os.path.abspath("models/xgboost_model.pkl")

print("\nSaving model to:")
print(model_path)

joblib.dump(model, model_path)

print("\n✅ Model saved successfully!")


# ============================================================
# 9. VERIFY MODEL FILE
# ============================================================

if os.path.exists(model_path):

    file_size = os.path.getsize(model_path)

    print("✅ Model file exists!")
    print("Model file size:", file_size, "bytes")

    if file_size > 0:
        print("✅ Model file is NOT empty.")
    else:
        print("❌ WARNING: Model file is EMPTY.")

else:

    print("❌ ERROR: Model file was NOT created.")


# ============================================================
# 10. PREDICT DEFECT PROBABILITY
# ============================================================

y_probability = model.predict_proba(X_test)[:, 1]


# ============================================================
# 11. APPLY THRESHOLD
# ============================================================

threshold = 0.5

y_pred = (y_probability >= threshold).astype(int)


# ============================================================
# 12. SHOW FIRST 10 PREDICTIONS
# ============================================================

print("\nFirst 10 defect predictions:")

for i in range(min(10, len(y_test))):

    probability = y_probability[i]
    prediction = y_pred[i]
    actual = y_test.iloc[i]

    print(
        f"Module {i + 1}: "
        f"Risk = {probability:.2%}, "
        f"Prediction = {prediction}, "
        f"Actual = {actual}"
    )


# ============================================================
# 13. EVALUATION
# ============================================================

print("\n" + "=" * 60)
print("XGBOOST RESULTS")
print("=" * 60)

print(
    classification_report(
        y_test,
        y_pred,
        target_names=["Non-defective", "Defective"]
    )
)


# ============================================================
# 14. CONFUSION MATRIX
# ============================================================

print("Confusion Matrix:")

print(confusion_matrix(y_test, y_pred))


print("\n" + "=" * 60)
print("✅ XGBOOST SCRIPT COMPLETED SUCCESSFULLY")
print("=" * 60)
