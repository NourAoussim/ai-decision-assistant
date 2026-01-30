# Mettre le projet sur GitHub

## 1. Créer le dépôt sur GitHub

1. Va sur **https://github.com/new**
2. **Repository name** : par ex. `ai-decision-assistant`
3. **Description** (optionnel) : *Assistant IA pour analyser des données, détecter des anomalies et expliquer les décisions (SHAP/LIME)*
4. Choisis **Public**
5. **Ne coche pas** "Add a README" (le projet en a déjà un)
6. Clique sur **Create repository**

## 2. Lier le projet local et pousser

Dans PowerShell, depuis le dossier du projet :

```powershell
cd C:\Users\nour.aoussim\ai-decision-assistant

git init
git add .
git commit -m "Initial commit: AI Decision Assistant (backend FastAPI, frontend React, SHAP/LIME)"

git branch -M main
git remote add origin https://github.com/TON_USERNAME/ai-decision-assistant.git
git push -u origin main
```

Remplace **TON_USERNAME** par ton identifiant GitHub (ex. `nour-aoussim`).

Si GitHub te demande de t’authentifier : utilise un **Personal Access Token** (Settings → Developer settings → Personal access tokens) comme mot de passe à la place de ton mot de passe GitHub.
