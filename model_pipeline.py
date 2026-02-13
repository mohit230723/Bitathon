import pandas as pd
import numpy as np
import logging
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score, confusion_matrix
import matplotlib.pyplot as plt

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class InefficiencyModel:
    def __init__(self):
        self.model = RandomForestClassifier(n_estimators=100, random_state=42, class_weight='balanced')
        self.features = None
        self.target = None
        self.feature_names = []
        
    def prepare_data(self, df: pd.DataFrame, include_age: bool = False):
        """
        Prepares features and target.
        Excludes TOTAL_COST and INEFFICIENCY_SCORE to prevent leakage.
        """
        logger.info("Preparing data for modeling...")
        
        # Define features
        feature_cols = [
            'CARE_FRAGMENTATION_INDEX',
            'CONTINUITY_OF_CARE_INDEX',
            'PROVIDER_SWITCHING_VELOCITY',
            'COST_ACCUMULATION_RATE',
            'DIAGNOSTIC_LATENCY',
            'UNIQUE_PROVIDERS',
            'TOTAL_VISITS',
            'BENE_SEX_IDENT_CD', 
            'BENE_RACE_CD'
        ]
        
        if include_age and 'AGE' in df.columns:
            feature_cols.append('AGE')
            
        # Check existence
        missing = [c for c in feature_cols if c not in df.columns]
        if missing:
            logger.warning(f"Missing columns: {missing}. Dropping from feature set.")
            feature_cols = [c for c in feature_cols if c in df.columns]
            
        self.feature_names = feature_cols
        self.features = df[feature_cols].fillna(0) # Simple imputation
        self.target = df['IS_INEFFICIENT']
        
        logger.info(f"Features: {self.feature_names}")
        return self.features, self.target

    def train(self, test_size=0.2):
        """
        Trains the model and evaluates.
        """
        if self.features is None:
            raise ValueError("Data not prepared. Call prepare_data() first.")
            
        X_train, X_test, y_train, y_test = train_test_split(
            self.features, self.target, test_size=test_size, random_state=42, stratify=self.target
        )
        
        logger.info(f"Training Random Forest on {len(X_train)} samples...")
        self.model.fit(X_train, y_train)
        
        logger.info("Evaluating...")
        y_pred = self.model.predict(X_test)
        y_prob = self.model.predict_proba(X_test)[:, 1]
        
        print("\n--- Model Evaluation ---")
        print(classification_report(y_test, y_pred))
        
        auc = roc_auc_score(y_test, y_prob)
        print(f"ROC-AUC Score: {auc:.4f}")
        
        # Feature Importance
        importances = self.model.feature_importances_
        indices = np.argsort(importances)[::-1]
        
        print("\n--- Feature Importance ---")
        for f in range(len(self.feature_names)):
            print(f"{self.feature_names[indices[f]]}: {importances[indices[f]]:.4f}")
            
        return auc

if __name__ == "__main__":
    pass
