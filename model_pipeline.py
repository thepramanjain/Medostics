import pandas as pd
import json
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
import os

def run_pipeline(train_path, test_path, output_dir):
    print(f"Loading training data from {train_path}...")
    train_df = pd.read_csv(train_path)
    if 'Unnamed: 133' in train_df.columns:
        train_df = train_df.drop(columns=['Unnamed: 133'])
        
    print(f"Loading testing data from {test_path}...")
    test_df = pd.read_csv(test_path)
    if 'Unnamed: 133' in test_df.columns:
        test_df = test_df.drop(columns=['Unnamed: 133'])
    
    # Extract features (all columns except the last one) and target (the last column)
    X_train = train_df.iloc[:, :-1]
    y_train = train_df.iloc[:, -1]
    
    X_test = test_df.iloc[:, :-1]
    y_test = test_df.iloc[:, -1]
    
    # Save the feature names (symptoms) to a JSON file for the frontend
    feature_names = X_train.columns.tolist()
    features_path = os.path.join(output_dir, "features.json")
    with open(features_path, "w") as f:
        json.dump(feature_names, f)
    print(f"Saved {len(feature_names)} features to {features_path}")

    # Train the Random Forest model
    print("Training RandomForestClassifier...")
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)

    # Test the model
    print("\nExecuting Analysis on Testing Data...")
    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    print(f"Overall Testing Accuracy: {accuracy * 100:.2f}%\n")
    
    from sklearn.metrics import classification_report
    print("Detailed Classification Report (Testing Data):")
    print(classification_report(y_test, y_pred))

    # Save the trained model
    model_path = os.path.join(output_dir, "medical_model.joblib")
    joblib.dump(model, model_path)
    print(f"Model saved to {model_path}")
    print("Pipeline completed successfully!")

if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # Assuming Training.csv and Testing.csv are in the parent directory 'e:\\python dataset'
    train_path = os.path.abspath(os.path.join(current_dir, "..", "Training.csv"))
    test_path = os.path.abspath(os.path.join(current_dir, "..", "Testing.csv"))
    
    if not os.path.exists(train_path) or not os.path.exists(test_path):
        print("Error: Dataset(s) not found.")
        print("Please ensure both Training.csv and Testing.csv are in the 'e:\\python dataset' folder.")
    else:
        run_pipeline(train_path, test_path, current_dir)
