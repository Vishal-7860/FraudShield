import os
import pickle
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, roc_auc_score, confusion_matrix

def generate_synthetic_data(num_samples=10000):
    print("Generating synthetic banking transactions for model training...")
    np.random.seed(42)
    
    # 1. Feature: Amount (mixture of 96% retail < $1000 and 4% commercial/high-value up to $10,000)
    amount_retail = np.random.exponential(scale=200, size=int(num_samples * 0.96))
    amount_commercial = np.random.uniform(1000, 10000, size=num_samples - len(amount_retail))
    amount = np.concatenate([amount_retail, amount_commercial])
    # Seed shuffle to maintain reproducibility
    rng = np.random.default_rng(42)
    rng.shuffle(amount)
    
    # 2. Feature: Hour of day (0-23)
    hour_of_day = np.random.randint(0, 24, size=num_samples)
    
    # 3. Feature: Transaction type (0: Transfer, 1: Deposit, 2: Withdrawal)
    transaction_type = np.random.choice([0, 1, 2], size=num_samples, p=[0.5, 0.3, 0.2])
    
    # 4. Feature: Device type (0: Desktop, 1: Mobile, 2: Tablet)
    device_type = np.random.choice([0, 1, 2], size=num_samples, p=[0.4, 0.5, 0.1])
    
    # 5. Feature: Is new location (0: No, 1: Yes)
    is_new_location = np.random.choice([0, 1], size=num_samples, p=[0.85, 0.15])
    
    # 6. Feature: Risk score (0 to 100, based on IP reputation, proxies, etc.)
    risk_score = np.random.normal(loc=30, scale=15, size=num_samples)
    risk_score = np.clip(risk_score, 0, 100)
    
    # Create DataFrame
    df = pd.DataFrame({
        'amount': amount,
        'hour_of_day': hour_of_day,
        'transaction_type': transaction_type,
        'device_type': device_type,
        'is_new_location': is_new_location,
        'risk_score': risk_score
    })
    
    # Define rules to set is_fraud (labels) with some noise
    # We want a fraud rate around 3-5%
    fraud_prob = np.zeros(num_samples)
    
    for i in range(num_samples):
        prob = 0.01 # Base fraud rate
        
        # Rule 1: High transaction amount
        if df.loc[i, 'amount'] > 8000:
            prob += 0.8
        elif df.loc[i, 'amount'] > 4000:
            prob += 0.5
        elif df.loc[i, 'amount'] > 1500:
            prob += 0.20
            
        # Rule 2: Late night transfer/withdrawal from new location
        if df.loc[i, 'hour_of_day'] in [1, 2, 3, 4] and df.loc[i, 'transaction_type'] in [0, 2]:
            if df.loc[i, 'is_new_location'] == 1:
                prob += 0.35
            else:
                prob += 0.1
                
        # Rule 3: High IP reputation risk score
        if df.loc[i, 'risk_score'] > 75:
            prob += 0.4
        elif df.loc[i, 'risk_score'] > 60:
            prob += 0.15
            
        # Rule 4: Mobile transfers have slightly higher risk under certain constraints
        if df.loc[i, 'device_type'] == 1 and df.loc[i, 'amount'] > 2000:
            prob += 0.1
            
        # Cap probability at 0.99
        fraud_prob[i] = min(prob, 0.99)
        
    # Generate labels based on probabilities
    df['is_fraud'] = np.random.binomial(n=1, p=fraud_prob)
    
    print(f"Dataset generated. Total records: {len(df)}, Fraud cases: {df['is_fraud'].sum()} ({df['is_fraud'].mean() * 100:.2f}%)")
    return df

def train_and_evaluate():
    # 1. Generate data
    df = generate_synthetic_data()
    
    # 2. Split features and target
    X = df.drop('is_fraud', axis=1)
    y = df['is_fraud']
    
    # 3. Train/test split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    # 4. Standardize continuous features
    scaler = StandardScaler()
    # We want to scale continuous columns: amount, risk_score
    # But scaling all features is standard. Let's fit scaler on all features.
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # 5. Train Random Forest Classifier
    print("Training Random Forest Classifier...")
    model = RandomForestClassifier(n_estimators=100, random_state=42, class_weight='balanced', max_depth=10)
    model.fit(X_train_scaled, y_train)
    
    # 6. Evaluate Model
    y_pred = model.predict(X_test_scaled)
    y_pred_proba = model.predict_proba(X_test_scaled)[:, 1]
    
    print("\n--- Model Evaluation Results ---")
    print(f"ROC-AUC Score: {roc_auc_score(y_test, y_pred_proba):.4f}")
    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, y_pred))
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred))
    
    # Feature Importance
    feature_importances = pd.DataFrame({
        'Feature': X.columns,
        'Importance': model.feature_importances_
    }).sort_values(by='Importance', ascending=False)
    print("\nFeature Importances:")
    print(feature_importances)
    
    # 7. Save Model and Scaler
    os.makedirs('backend/ai', exist_ok=True)
    
    model_path = 'backend/ai/fraud_model.pkl'
    scaler_path = 'backend/ai/scaler.pkl'
    
    with open(model_path, 'wb') as f:
        pickle.dump(model, f)
    with open(scaler_path, 'wb') as f:
        pickle.dump(scaler, f)
        
    print(f"\nModel successfully saved to {model_path}")
    print(f"Scaler successfully saved to {scaler_path}")

if __name__ == '__main__':
    train_and_evaluate()
