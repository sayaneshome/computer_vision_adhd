import os
import numpy as np
import joblib
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

from src.data.loader import TDAHLoader


class ModelTrainer:
    """Trains SVM and Random Forest classifiers on the TDAH dataset."""

    def train(self, data_dir, output_dir, cv_folds=5):
        # 1. load data
        loader = TDAHLoader(data_dir)
        records = loader.load_all()
        X, y, feature_names = loader.get_feature_matrix(records)
        print(f"Loaded {len(records)} participants, {X.shape[1]} features each")
        print(f"  features: {feature_names}")
        print(f"  labels:   {int((y == 1).sum())} ADHD / {int((y == 0).sum())} control")

        # 2. impute NaN with column median
        imputer = SimpleImputer(strategy='median')
        X_imputed = imputer.fit_transform(X)

        # 3. scale features
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X_imputed)

        # 4. stratified k-fold cross-validation
        skf = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=42)

        svm_oof = np.zeros(len(y))  # out-of-fold predictions
        rf_oof = np.zeros(len(y))

        for train_idx, test_idx in skf.split(X_scaled, y):
            X_train, X_test = X_scaled[train_idx], X_scaled[test_idx]
            y_train = y[train_idx]

            svm = SVC(kernel="rbf", C=10, probability=True)
            svm.fit(X_train, y_train)
            svm_oof[test_idx] = svm.predict_proba(X_test)[:, 1]

            rf = RandomForestClassifier(n_estimators=200, random_state=42)
            rf.fit(X_train, y_train)
            rf_oof[test_idx] = rf.predict_proba(X_test)[:, 1]

        # 5. print out-of-fold AUC for each model
        svm_auc = roc_auc_score(y, svm_oof)
        rf_auc = roc_auc_score(y, rf_oof)
        print(f"SVM OOF AUC: {svm_auc:.3f}")
        print(f"RF  OOF AUC: {rf_auc:.3f}")

        # 6. retrain on FULL data (no held-out fold)
        final_svm = SVC(kernel="rbf", C=10, probability=True)
        final_svm.fit(X_scaled, y)

        final_rf = RandomForestClassifier(n_estimators=200)
        final_rf.fit(X_scaled, y)

        # 7. save everything
        os.makedirs(output_dir, exist_ok=True)
        joblib.dump(final_svm, os.path.join(output_dir, "svm_model.pkl"))
        joblib.dump(final_rf, os.path.join(output_dir, "rf_model.pkl"))
        joblib.dump(scaler, os.path.join(output_dir, "scaler.pkl"))
        joblib.dump(imputer, os.path.join(output_dir, "imputer.pkl"))
        print(f"Models saved to {output_dir}")