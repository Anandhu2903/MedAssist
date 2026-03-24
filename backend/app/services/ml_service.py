import joblib
import pandas as pd
import shap
import numpy as np

# ===============================
# Load trained pipeline model
# ===============================

MODEL_PATH = "pgx_ml_model.pkl"
pipeline = joblib.load(MODEL_PATH)

# Extract components
preprocessor = pipeline.named_steps["preprocessor"]
classifier = pipeline.named_steps["classifier"]

# Initialize SHAP explainer (TreeExplainer for RandomForest)
explainer = shap.TreeExplainer(classifier)


def predict_gene_drug_interaction(
    gene: str,
    gene_state: str,
    drug: str,
    gene_type: str,
    evidence_level: str,
    age_group: str,
    sex: str,
    ethnicity: str,
    dose: str,
    indication: str,
    compute_explanation: bool = True   # 🔥 New parameter
):

    # ===============================
    # 1️⃣ Build input dataframe
    # ===============================
    input_df = pd.DataFrame([{
        "drug": drug,
        "gene": gene,
        "gene_state": gene_state,
        "gene_type": gene_type,
        "evidence_level": evidence_level,
        "age_group": age_group,
        "sex": sex,
        "ethnicity": ethnicity,
        "dose": dose,
        "indication": indication
    }])

    # ===============================
    # 2️⃣ Predict normally (FAST)
    # ===============================
    prediction = pipeline.predict(input_df)[0]
    probabilities = pipeline.predict_proba(input_df)[0]
    confidence = float(np.max(probabilities))

    # ===============================
    # 3️⃣ If explanation not needed → RETURN FAST
    # ===============================
    if not compute_explanation:
        return prediction, round(confidence, 4), []

    # ===============================
    # 4️⃣ Prepare numeric matrix for SHAP
    # ===============================
    transformed_input = preprocessor.transform(input_df)

    # Convert sparse to dense if needed
    if hasattr(transformed_input, "toarray"):
        transformed_input = transformed_input.toarray()

    # Ensure numeric float dtype
    transformed_input = transformed_input.astype(np.float64)

    # ===============================
    # 5️⃣ Compute SHAP values
    # ===============================
    shap_values = explainer.shap_values(transformed_input)

    feature_names = preprocessor.get_feature_names_out()
    class_index = list(classifier.classes_).index(prediction)

    # Handle different SHAP output formats safely
    if isinstance(shap_values, list):
        # Older SHAP versions
        shap_for_class = shap_values[class_index][0]
    else:
        # Newer SHAP versions (3D array)
        shap_for_class = shap_values[0, :, class_index]

    # ===============================
    # 6️⃣ Sort top contributing features
    # ===============================
    feature_impact = list(zip(feature_names, shap_for_class))

    feature_impact_sorted = sorted(
        feature_impact,
        key=lambda x: abs(x[1]),
        reverse=True
    )

    top_features = [
        {
            "feature": str(name),
            "impact": round(float(value), 4)
        }
        for name, value in feature_impact_sorted[:5]
    ]

    # ===============================
    # 7️⃣ Return
    # ===============================
    return (
        prediction,
        round(confidence, 4),
        top_features
    )