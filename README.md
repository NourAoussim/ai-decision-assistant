# 📊 AI Decision Assistant

Outil qui analyse des données (ventes, logs, patients, users…) et **explique quoi faire** :

- **« Pourquoi les ventes chutent »** — tendances et causes
- **« Où agir en priorité »** — priorités d’action
- **Détection d’anomalies** — fraude, erreurs systèmes, bugs data, churn
- **Explications interprétables** — SHAP (importance globale), LIME (explication par instance)

## Démarrage rapide

**Python** : utilise **Python 3.11 ou 3.12** pour le backend. Sous Python 3.14, numpy/pandas n’ont pas encore de wheels et l’installation échoue sans compilateur C. Vérifier avec `python --version`.

### 1. Backend (Python)

```powershell
cd C:\Users\nour.aoussim\ai-decision-assistant\backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

(Si `uvicorn` n’est pas reconnu, utiliser `python -m uvicorn ...`.)

### 2. Frontend (React + Vite)

**À lancer depuis le dossier `frontend`** (pas `backend`) :

```powershell
cd C:\Users\nour.aoussim\ai-decision-assistant\frontend
npm install
npm run dev
```

Ouvrir **http://localhost:3000**. L’API est proxifiée sur `/api` → `http://127.0.0.1:8000`.

### 3. Tester avec des données de démo

Dans l’interface :

1. **Choisir un fichier** → sélectionner `data/ventes_demo.csv`
2. **Questions** : taper « Pourquoi les ventes chutent » ou « Où agir en priorité » → **Analyser**
3. **Anomalies** : cliquer sur **Détecter les anomalies** (ajuster la contamination si besoin)
4. **SHAP** : choisir une colonne cible (ex. `ventes`) → **Calculer SHAP**
5. **LIME** : choisir la cible, un index de ligne → **Explication LIME**

## Structure du projet

```
ai-decision-assistant/
├── backend/           # API FastAPI
│   ├── main.py        # Routes: upload, ask, anomalies, SHAP, LIME
│   ├── analysis.py    # Analyse tendances, réponses aux questions
│   ├── anomaly.py     # Isolation Forest (anomalies)
│   ├── explainability.py  # SHAP & LIME
│   └── requirements.txt
├── frontend/          # React + Vite + Tailwind
│   └── src/App.jsx    # Upload, onglets Questions / Anomalies / SHAP / LIME
├── data/
│   └── ventes_demo.csv
└── README.md
```

## API (résumé)

| Méthode | Endpoint | Description |
|--------|----------|-------------|
| POST   | `/upload` | Upload CSV/Excel → `session_id` + résumé |
| POST   | `/ask?session_id=...` | Question (ex. « Pourquoi les ventes chutent ») |
| POST   | `/anomalies?session_id=...&contamination=0.05` | Détection d’anomalies |
| POST   | `/explanations/shap?session_id=...&target_col=...` | Importance SHAP |
| POST   | `/explanations/lime?session_id=...&target_col=...&instance_index=0` | Explication LIME pour une ligne |

## Dépendances principales

- **Backend** : pandas, scikit-learn, shap, lime, fastapi, uvicorn
- **Frontend** : React 18, Vite, Tailwind CSS

## Notes

- Les fichiers uploadés sont stockés temporairement ; recharger le fichier si la session expire.
- Pour LIME, une **colonne cible** est requise (classification ou régression).
- SHAP peut tourner sans cible (modèle interne) ; avec une cible, les importances sont plus pertinentes.
