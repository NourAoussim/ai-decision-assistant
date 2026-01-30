"""
Analyse exploratoire et réponses aux questions business.
"""
import pandas as pd
import numpy as np
from typing import Any
from datetime import datetime


def load_data(file_path: str) -> pd.DataFrame:
    """Charge CSV ou Excel."""
    if file_path.endswith(".csv"):
        return pd.read_csv(file_path)
    if file_path.endswith((".xlsx", ".xls")):
        return pd.read_excel(file_path)
    raise ValueError("Format non supporté. Utilisez .csv ou .xlsx")


def infer_date_column(df: pd.DataFrame) -> str | None:
    """Détecte une colonne date/heure."""
    for col in df.columns:
        if df[col].dtype in ("datetime64[ns]", "object"):
            try:
                pd.to_datetime(df[col].dropna().head(100))
                return col
            except Exception:
                pass
    return None


def infer_numeric_columns(df: pd.DataFrame) -> list[str]:
    """Colonnes numériques exploitables."""
    return df.select_dtypes(include=[np.number]).columns.tolist()


def analyze_trends(df: pd.DataFrame, value_col: str, date_col: str | None) -> dict[str, Any]:
    """Analyse tendances (hausse/baisse) sur la colonne value_col."""
    if date_col and date_col in df.columns:
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        df = df.dropna(subset=[date_col, value_col])
        df = df.sort_values(date_col)
        # Agrégation par période (mois si beaucoup de points)
        if len(df) > 31:
            df["_period"] = df[date_col].dt.to_period("M")
            agg = df.groupby("_period")[value_col].agg(["sum", "mean", "count"])
            recent = agg.iloc[-3:][value_col] if "sum" in agg.columns else agg.iloc[-3:]
            first_col = agg.columns[0]
            recent_vals = agg[first_col].iloc[-3:].values
        else:
            recent_vals = df[value_col].tail(10).values
        if len(recent_vals) >= 2:
            trend_pct = (recent_vals[-1] - recent_vals[0]) / (recent_vals[0] or 1) * 100
            direction = "baisse" if trend_pct < 0 else "hausse"
            return {
                "direction": direction,
                "variation_pct": round(float(trend_pct), 2),
                "recent_values": recent_vals.tolist(),
                "message": f"Tendance en {direction} d'environ {abs(round(trend_pct, 1))}% sur la période récente.",
            }
        return {"direction": "inconnu", "message": "Pas assez de points pour calculer la tendance."}
    return {"direction": "inconnu", "message": "Pas de colonne date détectée pour la tendance."}


def answer_question(
    df: pd.DataFrame,
    question: str,
    date_col: str | None,
    numeric_cols: list[str],
) -> dict[str, Any]:
    """
    Répond à des questions en langage naturel de type:
    - "Pourquoi les ventes chutent"
    - "Où agir en priorité"
    """
    q = question.lower().strip()
    results: dict[str, Any] = {"question": question, "answers": [], "priorities": []}

    # Ventes / métrique qui chute
    if any(w in q for w in ["vente", "chute", "baisse", "chutent", "régress"]):
        if not numeric_cols:
            results["answers"].append("Aucune colonne numérique trouvée pour analyser les ventes.")
        else:
            main_col = numeric_cols[0]
            trend = analyze_trends(df, main_col, date_col)
            results["answers"].append(trend.get("message", str(trend)))
            if trend.get("direction") == "baisse":
                results["priorities"].append(
                    f"Priorité 1: Analyser les causes de la baisse sur '{main_col}' (segments, périodes, produits)."
                )

    # Où agir en priorité
    if any(w in q for w in ["priorité", "agir", "où", "focus", "concentrer"]):
        if numeric_cols:
            # Détecter les colonnes avec plus de variance / impact potentiel
            impacts = []
            for col in numeric_cols:
                s = df[col].dropna()
                if len(s) > 1:
                    cv = s.std() / (s.mean() or 1) * 100
                    impacts.append((col, abs(float(cv)), s.sum()))
            impacts.sort(key=lambda x: -x[1])
            for col, cv, total in impacts[:5]:
                results["priorities"].append(
                    f"• {col}: forte variabilité (CV≈{cv:.0f}%) — bon candidat pour agir."
                )
        else:
            results["priorities"].append("Chargez des données avec des colonnes numériques pour voir les priorités.")

    # Churn / utilisateurs
    if any(w in q for w in ["churn", "utilisateur", "user", "client", "perte"]):
        results["answers"].append(
            "Pour le churn: identifiez une colonne 'actif' ou 'date_dernière_activité' et utilisez l'onglet Anomalies pour repérer les comportements à risque."
        )
        results["priorities"].append("Priorité: croiser avec les explications SHAP/LIME pour comprendre les facteurs de churn.")

    if not results["answers"] and not results["priorities"]:
        results["answers"].append(
            "Posez une question du type: 'Pourquoi les ventes chutent', 'Où agir en priorité', ou 'Churn utilisateurs'."
        )

    return results


def get_summary(df: pd.DataFrame) -> dict[str, Any]:
    """Résumé pour l'interface."""
    date_col = infer_date_column(df)
    numeric_cols = infer_numeric_columns(df)
    return {
        "rows": len(df),
        "columns": list(df.columns),
        "date_column": date_col,
        "numeric_columns": numeric_cols,
        "preview": df.head(5).fillna("").to_dict(orient="records"),
    }
