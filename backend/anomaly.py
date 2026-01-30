"""
Détection d'anomalies: fraude, erreurs, bugs data, comportements à risque.
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler, LabelEncoder
from typing import Any


def prepare_for_anomaly(df: pd.DataFrame, numeric_cols: list[str] | None = None) -> tuple[pd.DataFrame, dict]:
    """
    Prépare le DataFrame: seulement numériques, ou encodage des catégorielles.
    Retourne (X_encoded, mapping pour interprétation).
    """
    if numeric_cols:
        X = df[numeric_cols].copy()
    else:
        X = df.select_dtypes(include=[np.number]).copy()
    if X.empty:
        # Encoder les catégorielles
        obj_cols = df.select_dtypes(include=["object"]).columns.tolist()
        le_map = {}
        X = pd.DataFrame(index=df.index)
        for col in obj_cols:
            le = LabelEncoder()
            X[col] = le.fit_transform(df[col].astype(str).fillna("NA"))
            le_map[col] = dict(zip(le.classes_, le.transform(le.classes_)))
    X = X.fillna(X.median())
    return X, {}


def detect_anomalies(
    df: pd.DataFrame,
    numeric_cols: list[str] | None = None,
    contamination: float = 0.05,
) -> dict[str, Any]:
    """
    Isolation Forest pour détecter anomalies (fraude, erreurs, outliers).
    contamination: proportion attendue d'anomalies (défaut 5%).
    """
    X, _ = prepare_for_anomaly(df, numeric_cols)
    if X.empty or len(X) < 10:
        return {"error": "Pas assez de données numériques pour la détection d'anomalies."}
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    clf = IsolationForest(contamination=contamination, random_state=42)
    pred = clf.fit_predict(X_scaled)
    scores = -clf.score_samples(X_scaled)  # plus haut = plus anomalie
    df_result = df.copy()
    df_result["_anomaly_score"] = scores
    df_result["_is_anomaly"] = pred == -1
    anomalies = df_result[df_result["_is_anomaly"]].sort_values("_anomaly_score", ascending=False)
    return {
        "total_anomalies": int((pred == -1).sum()),
        "total_points": len(df),
        "anomaly_rate_pct": round(100 * (pred == -1).sum() / len(df), 2),
        "top_anomalies": anomalies.head(20).drop(columns=["_is_anomaly"]).to_dict(orient="records"),
        "columns_used": list(X.columns),
        "message": f"{int((pred == -1).sum())} anomalie(s) détectée(s) ({contamination*100:.0f}% attendu). Consultez les explications SHAP/LIME pour comprendre pourquoi.",
    }
