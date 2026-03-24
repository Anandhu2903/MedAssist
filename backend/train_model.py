import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score

# ==========================
# 1. Load Dataset
# ==========================

DATASET_PATH = "dataset/pgx_dataset.csv"

df = pd.read_csv(DATASET_PATH)

# Clean column names
df.columns = df.columns.str.strip().str.lower()

# ==========================
# 2. Define Features & Target
# ==========================

feature_columns = [
    "drug",
    "gene",
    "gene_state",
    "gene_type",
    "evidence_level",
    "age_group",
    "sex",
    "ethnicity",
    "dose",
    "indication",
]

# Ensure all feature columns exist
for col in feature_columns:
    if col not in df.columns:
        raise Exception(f"Missing required column in dataset: {col}")

# Clean and convert all feature values to string
for col in feature_columns:
    df[col] = df[col].astype(str).str.strip()

# Target column
if "label" not in df.columns:
    raise Exception("Missing required column in dataset: label")

df["label"] = df["label"].astype(str).str.strip()

X = df[feature_columns]
y = df["label"]

# ==========================
# 3. Train-Test Split
# ==========================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

# ==========================
# 4. Preprocessing (Encoding)
# ==========================

categorical_features = feature_columns

preprocessor = ColumnTransformer(
    transformers=[
        ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_features)
    ]
)

# ==========================
# 5. Build Model Pipeline
# ==========================

model = RandomForestClassifier(
    n_estimators=200,
    max_depth=None,
    random_state=42,
    class_weight="balanced",
    n_jobs=-1   # Use all CPU cores
)

pipeline = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        ("classifier", model)
    ]
)

# ==========================
# 6. Train Model
# ==========================

print("Training model...")
pipeline.fit(X_train, y_train)

# ==========================
# 7. Evaluate Model
# ==========================

y_pred = pipeline.predict(X_test)

print("\nAccuracy:", accuracy_score(y_test, y_pred))
print("\nClassification Report:\n")
print(classification_report(y_test, y_pred))

# ==========================
# 8. Save Model
# ==========================

joblib.dump(pipeline, "pgx_ml_model.pkl")

print("\nModel saved successfully as pgx_ml_model.pkl")