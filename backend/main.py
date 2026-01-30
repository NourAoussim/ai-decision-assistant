"""
API FastAPI pour l'AI Decision Assistant.
"""
import os
import tempfile
import uuid
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from analysis import load_data, get_summary, answer_question, infer_date_column, infer_numeric_columns
from anomaly import detect_anomalies
from explainability import get_shap_explanations, get_lime_explanations

app = FastAPI(title="AI Decision Assistant", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path(tempfile.gettempdir()) / "ai_decision_uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
# In-memory store for current dataset (path + df summary); for demo we re-read file when needed
_data_store: dict[str, str] = {}  # session_id -> file_path


class QuestionRequest(BaseModel):
    question: str


@app.get("/")
async def root():
    """Page d'accueil : l'interface est sur http://localhost:3000"""
    return {
        "message": "API AI Decision Assistant",
        "docs": "http://127.0.0.1:8000/docs",
        "frontend": "Ouvrez l'interface sur http://localhost:3000 (npm run dev dans frontend)",
    }


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    """Upload CSV ou Excel. Retourne summary + session_id pour les requêtes suivantes."""
    suffix = Path(file.filename).suffix.lower()
    if suffix not in (".csv", ".xlsx", ".xls"):
        raise HTTPException(400, "Format accepté: .csv ou .xlsx")
    path = UPLOAD_DIR / f"{uuid.uuid4()}{suffix}"
    content = await file.read()
    path.write_bytes(content)
    try:
        df = load_data(str(path))
    except Exception as e:
        path.unlink(missing_ok=True)
        raise HTTPException(400, f"Fichier invalide: {e}")
    summary = get_summary(df)
    session_id = str(uuid.uuid4())
    _data_store[session_id] = str(path)
    return {"session_id": session_id, "summary": summary}


def _get_df(session_id: str):
    if session_id not in _data_store:
        raise HTTPException(404, "Session expirée ou invalide. Re-uploadez le fichier.")
    path = _data_store[session_id]
    if not Path(path).exists():
        raise HTTPException(404, "Fichier temporaire supprimé. Re-uploadez.")
    return load_data(path), path


@app.post("/ask")
async def ask(session_id: str = Query(...), body: QuestionRequest | None = None):
    """Répond à une question type 'Pourquoi les ventes chutent', 'Où agir en priorité'."""
    q = (body.question if body else "").strip() or "Où agir en priorité ?"
    df, _ = _get_df(session_id)
    date_col = infer_date_column(df)
    numeric_cols = infer_numeric_columns(df)
    return answer_question(df, q, date_col, numeric_cols)


@app.post("/anomalies")
async def anomalies(
    session_id: str = Query(...),
    contamination: float = Query(0.05, ge=0.01, le=0.5),
):
    """Détection d'anomalies (fraude, erreurs, outliers)."""
    df, _ = _get_df(session_id)
    numeric_cols = infer_numeric_columns(df)
    return detect_anomalies(df, numeric_cols=numeric_cols or None, contamination=contamination)


@app.post("/explanations/shap")
async def explanations_shap(
    session_id: str = Query(...),
    target_col: str | None = Query(None),
):
    """Importance globale des features (SHAP)."""
    df, _ = _get_df(session_id)
    numeric_cols = infer_numeric_columns(df)
    return get_shap_explanations(df, target_col=target_col or None, numeric_cols=numeric_cols)


@app.post("/explanations/lime")
async def explanations_lime(
    session_id: str = Query(...),
    target_col: str | None = Query(None),
    instance_index: int = Query(0, ge=0),
):
    """Explication LIME pour une instance."""
    df, _ = _get_df(session_id)
    numeric_cols = infer_numeric_columns(df)
    return get_lime_explanations(
        df, target_col=target_col, instance_index=instance_index, numeric_cols=numeric_cols
    )


@app.get("/health")
def health():
    return {"status": "ok"}
