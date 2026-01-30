"""
Explications interprétables: SHAP et LIME.
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.preprocessing import StandardScaler, LabelEncoder
from typing import Any
import warnings

warnings.filterwarnings("ignore", category=UserWarning)

try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False

try:
    import lime
    import lime.lime_tabular
    HAS_LIME = True
except ImportError:
    HAS_LIME = False


def _prepare_X_y(df: pd.DataFrame, target_col: str | None, numeric_cols: list[str] | None):
    """Prépare X (features) et y (target) pour modèle + explications."""
    if numeric_cols is None:
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if target_col and target_col in df.columns:
        numeric_cols = [c for c in numeric_cols if c != target_col]
    if not numeric_cols:
        return None, None, None
    X = df[numeric_cols].fillna(df[numeric_cols].median())
    if target_col and target_col in df.columns:
        y = df[target_col]
        if y.dtype in (object, "bool") or y.nunique() < 20:
            le = LabelEncoder()
            y = le.fit_transform(y.astype(str).fillna("NA"))
            is_classification = True
        else:
            is_classification = False
        return X, y, is_classification
    return X, None, None


def get_shap_explanations(
    df: pd.DataFrame,
    target_col: str | None = None,
    numeric_cols: list[str] | None = None,
    max_samples: int = 500,
) -> dict[str, Any]:
    """
    Importance globale des features (SHAP) pour comprendre ce qui drive la cible ou les anomalies.
    """
    if not HAS_SHAP:
        return {"error": "SHAP n'est pas installé. Pip install shap."}
    X, y, is_clf = _prepare_X_y(df, target_col, numeric_cols)
    if X is None or X.empty:
        return {"error": "Aucune colonne numérique utilisable."}
    if len(X) > max_samples:
        X = X.sample(n=max_samples, random_state=42)
        if y is not None:
            y = y.loc[X.index]
    X = X.fillna(X.median())
    if y is not None:
        model = RandomForestClassifier(n_estimators=50, random_state=42) if is_clf else RandomForestRegressor(n_estimators=50, random_state=42)
        model.fit(X, y)
        explainer = shap.TreeExplainer(model)
        shap_values = explainer.shap_values(X)
        if isinstance(shap_values, list):
            shap_values = shap_values[1]  # classe positive en binaire
        mean_abs = np.abs(shap_values).mean(axis=0)
    else:
        # Pas de cible: on utilise un modèle de prédiction du score d'anomalie si fourni
        if "_anomaly_score" in df.columns:
            y = df.loc[X.index, "_anomaly_score"]
            model = RandomForestRegressor(n_estimators=50, random_state=42)
            model.fit(X, y)
        else:
            model = RandomForestRegressor(n_estimators=50, random_state=42)
            model.fit(X, np.arange(len(X)))  # dummy pour avoir un modèle
        explainer = shap.TreeExplainer(model)
        shap_values = explainer.shap_values(X)
        mean_abs = np.abs(shap_values).mean(axis=0)
    order = np.argsort(-mean_abs)
    importance = [{"feature": X.columns[i], "importance": round(float(mean_abs[i]), 4)} for i in order]
    return {
        "method": "SHAP",
        "message": "Les features en haut contribuent le plus (positivement ou négativement) au modèle.",
        "importance": importance[:15],
    }


def get_lime_explanations(
    df: pd.DataFrame,
    target_col: str | None,
    instance_index: int = 0,
    numeric_cols: list[str] | None = None,
) -> dict[str, Any]:
    """
    Explication LIME pour une instance donnée (pourquoi ce point est anomalie / cette prédiction).
    """
    if not HAS_LIME:
        return {"error": "LIME n'est pas installé. Pip install lime."}
    X, y, is_clf = _prepare_X_y(df, target_col, numeric_cols)
    if X is None or y is None:
        return {"error": "Indiquez une colonne cible (target) pour LIME."}
    X = X.fillna(X.median())
    model = RandomForestClassifier(n_estimators=50, random_state=42) if is_clf else RandomForestRegressor(n_estimators=50, random_state=42)
    model.fit(X, y)
    mode = "classification" if is_clf else "regression"
    explainer = lime.lime_tabular.LimeTabularExplainer(
        X.values,
        feature_names=X.columns.tolist(),
        mode=mode,
        random_state=42,
    )
    row = X.iloc[instance_index]
    num_features = min(10, len(X.columns))
    exp = explainer.explain_instance(row.values, model.predict, num_features=num_features)
    explanation = exp.as_list()
    return {
        "method": "LIME",
        "instance_index": instance_index,
        "message": f"Explication pour la ligne {instance_index}: quelles features poussent la prédiction dans un sens ou l'autre.",
        "explanation": [{"feature": name, "weight": round(w, 4)} for name, w in explanation],
    }
