"""
End-to-end dataset test: load TSV participants → extract 7 biomarkers →
classify with saved SVM+RF ensemble → print per-participant results.
No webcam required.
"""

import joblib
import numpy as np
from sklearn.metrics import accuracy_score, roc_auc_score, classification_report

from src.data.loader import TDAHLoader

DATA_DIR  = "data/raw/tdah_fake"
MODEL_DIR = "data/models"


def load_pipeline():
    imputer = joblib.load(f"{MODEL_DIR}/imputer.pkl")
    scaler  = joblib.load(f"{MODEL_DIR}/scaler.pkl")
    svm     = joblib.load(f"{MODEL_DIR}/svm_model.pkl")
    rf      = joblib.load(f"{MODEL_DIR}/rf_model.pkl")
    return imputer, scaler, svm, rf


def main():
    # 1. Load all participants and extract features
    loader  = TDAHLoader(DATA_DIR)
    records = loader.load_all()
    X, y, feature_names = loader.get_feature_matrix(records)

    print(f"Dataset: {len(records)} participants, {X.shape[1]} features")
    print(f"  ADHD (label=1): {y.sum()}   Control (label=0): {(y==0).sum()}")
    print()

    # 2. Load trained pipeline
    imputer, scaler, svm, rf = load_pipeline()

    # 3. Preprocess
    X_imp    = imputer.transform(X)
    X_scaled = scaler.transform(X_imp)

    # 4. Predict
    svm_prob = svm.predict_proba(X_scaled)[:, 1]
    rf_prob  = rf.predict_proba(X_scaled)[:, 1]
    ensemble = (svm_prob + rf_prob) / 2
    preds    = (ensemble >= 0.5).astype(int)

    # 5. Per-participant table
    print(f"{'ID':<12} {'Actual':<10} {'Predicted':<12} {'Score':>6}  {'Correct'}")
    print("-" * 55)
    for i, record in enumerate(records):
        actual    = "ADHD"    if y[i] == 1    else "Control"
        predicted = "ADHD"    if preds[i] == 1 else "Control"
        mark      = "✓" if preds[i] == y[i] else "✗"
        print(f"{record.participant_id:<12} {actual:<10} {predicted:<12} {ensemble[i]:>6.3f}  {mark}")

    # 6. Summary metrics
    acc = accuracy_score(y, preds)
    auc = roc_auc_score(y, ensemble)
    print()
    print(f"Accuracy : {acc:.0%}")
    print(f"AUC      : {auc:.3f}")
    print()
    print(classification_report(y, preds, target_names=["Control", "ADHD"]))


if __name__ == "__main__":
    main()
