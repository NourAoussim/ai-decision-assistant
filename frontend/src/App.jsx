import React, { useState } from 'react'

const API = '/api'

export default function App() {
  const [sessionId, setSessionId] = useState(null)
  const [summary, setSummary] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState(null)
  const [asking, setAsking] = useState(false)
  const [anomalies, setAnomalies] = useState(null)
  const [anomaliesLoading, setAnomaliesLoading] = useState(false)
  const [contamination, setContamination] = useState(0.05)
  const [shapResult, setShapResult] = useState(null)
  const [shapLoading, setShapLoading] = useState(false)
  const [targetCol, setTargetCol] = useState('')
  const [limeResult, setLimeResult] = useState(null)
  const [limeLoading, setLimeLoading] = useState(false)
  const [limeIndex, setLimeIndex] = useState(0)
  const [activeTab, setActiveTab] = useState('ask')

  const handleUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    setAnswer(null)
    setAnomalies(null)
    setShapResult(null)
    setLimeResult(null)
    try {
      const form = new FormData()
      form.append('file', file)
      const res = await fetch(`${API}/upload`, { method: 'POST', body: form })
      const text = await res.text()
      if (!res.ok) {
        let msg = text
        try {
          const j = JSON.parse(text)
          msg = j.detail || (Array.isArray(j.detail) ? j.detail.map(d => d.msg || d).join(', ') : text)
        } catch (_) {}
        throw new Error(msg || `Erreur serveur (${res.status})`)
      }
      const data = JSON.parse(text)
      setSessionId(data.session_id)
      setSummary(data.summary)
      setTargetCol(data.summary?.numeric_columns?.[0] || '')
    } catch (err) {
      const msg = err.message || String(err)
      const needBackend = (msg.includes('fetch') || msg.includes('Network') || msg.includes('Failed') || msg.includes('502') || msg.includes('503'))
      const hint = needBackend
        ? '\n\n→ Démarrez le backend : dans ai-decision-assistant\\backend, activez le venv puis : python -m uvicorn main:app --host 127.0.0.1 --port 8000'
        : ''
      alert('Erreur upload: ' + msg + hint)
    } finally {
      setUploading(false)
    }
  }

  const askQuestion = async (suggestedQ) => {
    const q = (suggestedQ ?? question).trim()
    if (!sessionId || !q) return
    setQuestion(q)
    setAsking(true)
    setAnswer(null)
    try {
      const res = await fetch(`${API}/ask?session_id=${sessionId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q }),
      })
      if (!res.ok) throw new Error(await res.text())
      const data = await res.json()
      setAnswer(data)
    } catch (err) {
      alert('Erreur: ' + (err.message || err))
    } finally {
      setAsking(false)
    }
  }

  const runAnomalies = async () => {
    if (!sessionId) return
    setAnomaliesLoading(true)
    setAnomalies(null)
    try {
      const res = await fetch(
        `${API}/anomalies?session_id=${sessionId}&contamination=${contamination}`,
        { method: 'POST' }
      )
      if (!res.ok) throw new Error(await res.text())
      const data = await res.json()
      setAnomalies(data)
    } catch (err) {
      alert('Erreur: ' + (err.message || err))
    } finally {
      setAnomaliesLoading(false)
    }
  }

  const runShap = async () => {
    if (!sessionId) return
    setShapLoading(true)
    setShapResult(null)
    try {
      const url = targetCol
        ? `${API}/explanations/shap?session_id=${sessionId}&target_col=${encodeURIComponent(targetCol)}`
        : `${API}/explanations/shap?session_id=${sessionId}`
      const res = await fetch(url, { method: 'POST' })
      if (!res.ok) throw new Error(await res.text())
      const data = await res.json()
      setShapResult(data)
    } catch (err) {
      alert('Erreur: ' + (err.message || err))
    } finally {
      setShapLoading(false)
    }
  }

  const runLime = async () => {
    if (!sessionId) return
    setLimeLoading(true)
    setLimeResult(null)
    try {
      const params = new URLSearchParams({
        session_id: sessionId,
        instance_index: String(limeIndex),
      })
      if (targetCol) params.set('target_col', targetCol)
      const res = await fetch(`${API}/explanations/lime?${params}`, { method: 'POST' })
      if (!res.ok) throw new Error(await res.text())
      const data = await res.json()
      setLimeResult(data)
    } catch (err) {
      alert('Erreur: ' + (err.message || err))
    } finally {
      setLimeLoading(false)
    }
  }

  const suggestedQuestions = [
    'Pourquoi les ventes chutent',
    "Où agir en priorité",
    'Churn utilisateurs',
  ]

  return (
    <div className="min-h-screen text-slate-200">
      <header className="border-b border-slate-700/50 bg-slate-900/80 backdrop-blur">
        <div className="max-w-5xl mx-auto px-4 py-4 flex items-center gap-3">
          <span className="text-2xl" aria-hidden>📊</span>
          <h1 className="text-xl font-semibold text-white">AI Decision Assistant</h1>
          <span className="text-slate-400 text-sm ml-2">
            Analyse de données • Anomalies • SHAP & LIME
          </span>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 py-8">
        {/* Upload */}
        <section className="mb-8">
          <label className="block text-sm font-medium text-slate-400 mb-2">
            Charger vos données (CSV ou Excel)
          </label>
          <div className="flex items-center gap-4 flex-wrap">
            <label className="cursor-pointer px-4 py-2 rounded-lg bg-brand-600 hover:bg-brand-500 text-white font-medium transition">
              {uploading ? 'Chargement…' : 'Choisir un fichier'}
              <input
                type="file"
                accept=".csv,.xlsx,.xls"
                className="hidden"
                onChange={handleUpload}
                disabled={uploading}
              />
            </label>
            {summary && (
              <div className="flex items-center gap-2 text-slate-400 text-sm">
                <span className="w-2 h-2 rounded-full bg-emerald-500" />
                {summary.rows} lignes, {summary.columns?.length || 0} colonnes
                {summary.numeric_columns?.length ? (
                  <span className="text-slate-500">
                    • Numériques: {summary.numeric_columns.join(', ')}
                  </span>
                ) : null}
              </div>
            )}
          </div>
        </section>

        {!sessionId && (
          <div className="rounded-xl border border-slate-600/50 bg-slate-800/40 p-6 text-center text-slate-400">
            Uploadez un fichier CSV ou Excel pour commencer. Vous pourrez poser des questions,
            détecter des anomalies et obtenir des explications SHAP/LIME.
          </div>
        )}

        {sessionId && (
          <>
            <div className="flex gap-2 border-b border-slate-700 mb-6">
              {[
                { id: 'ask', label: 'Questions' },
                { id: 'anomalies', label: 'Anomalies' },
                { id: 'shap', label: 'SHAP' },
                { id: 'lime', label: 'LIME' },
              ].map(({ id, label }) => (
                <button
                  key={id}
                  onClick={() => setActiveTab(id)}
                  className={`px-4 py-2 rounded-t-lg font-medium transition ${
                    activeTab === id
                      ? 'bg-slate-700 text-white'
                      : 'text-slate-400 hover:text-white hover:bg-slate-700/50'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            {activeTab === 'ask' && (
              <section className="space-y-4">
                <div className="flex gap-2 flex-wrap">
                  <input
                    type="text"
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && askQuestion()}
                    placeholder="Ex: Pourquoi les ventes chutent ? Où agir en priorité ?"
                    className="flex-1 min-w-[280px] px-4 py-2 rounded-lg bg-slate-800 border border-slate-600 text-white placeholder-slate-500 focus:ring-2 focus:ring-brand-500 focus:border-transparent"
                  />
                  <button
                    onClick={askQuestion}
                    disabled={asking}
                    className="px-4 py-2 rounded-lg bg-brand-600 hover:bg-brand-500 text-white font-medium disabled:opacity-50"
                  >
                    {asking ? '…' : 'Analyser'}
                  </button>
                </div>
                <div className="flex gap-2 flex-wrap">
                  {suggestedQuestions.map((q) => (
                    <button
                      key={q}
                      onClick={() => askQuestion(q)}
                      className="px-3 py-1.5 rounded-lg bg-slate-700/60 hover:bg-slate-600 text-slate-300 text-sm"
                    >
                      {q}
                    </button>
                  ))}
                </div>
                {answer && (
                  <div className="rounded-xl border border-slate-600/50 bg-slate-800/40 p-5 space-y-3">
                    <h3 className="font-semibold text-white">Réponse</h3>
                    {(answer.answers || []).map((a, i) => (
                      <p key={i} className="text-slate-300">{a}</p>
                    ))}
                    {(answer.priorities || []).length > 0 && (
                      <>
                        <h4 className="text-sm font-medium text-slate-400 mt-3">Priorités</h4>
                        <ul className="list-disc list-inside text-slate-300 space-y-1">
                          {answer.priorities.map((p, i) => (
                            <li key={i}>{p}</li>
                          ))}
                        </ul>
                      </>
                    )}
                  </div>
                )}
              </section>
            )}

            {activeTab === 'anomalies' && (
              <section className="space-y-4">
                <div className="flex items-center gap-4 flex-wrap">
                  <label className="flex items-center gap-2 text-slate-400">
                    Contamination (part d'anomalies attendue)
                    <input
                      type="number"
                      min="0.01"
                      max="0.5"
                      step="0.01"
                      value={contamination}
                      onChange={(e) => setContamination(Number(e.target.value))}
                      className="w-20 px-2 py-1 rounded bg-slate-800 border border-slate-600 text-white"
                    />
                  </label>
                  <button
                    onClick={runAnomalies}
                    disabled={anomaliesLoading}
                    className="px-4 py-2 rounded-lg bg-amber-600 hover:bg-amber-500 text-white font-medium disabled:opacity-50"
                  >
                    {anomaliesLoading ? 'Détection…' : 'Détecter les anomalies'}
                  </button>
                </div>
                {anomalies?.error && (
                  <p className="text-amber-400">{anomalies.error}</p>
                )}
                {anomalies && !anomalies.error && (
                  <div className="rounded-xl border border-slate-600/50 bg-slate-800/40 p-5 space-y-3">
                    <p className="text-slate-300">{anomalies.message}</p>
                    <p className="text-sm text-slate-400">
                      {anomalies.total_anomalies} anomalie(s) sur {anomalies.total_points} points
                      ({anomalies.anomaly_rate_pct}%)
                    </p>
                    {anomalies.top_anomalies?.length > 0 && (
                      <div className="overflow-x-auto">
                        <table className="w-full text-sm text-left">
                          <thead>
                            <tr className="text-slate-400 border-b border-slate-600">
                              {Object.keys(anomalies.top_anomalies[0])
                                .filter((k) => !k.startsWith('_'))
                                .map((k) => (
                                  <th key={k} className="py-2 pr-3">{k}</th>
                                ))}
                              <th className="py-2">Score anomalie</th>
                            </tr>
                          </thead>
                          <tbody>
                            {anomalies.top_anomalies.slice(0, 10).map((row, i) => (
                              <tr key={i} className="border-b border-slate-700/50">
                                {Object.entries(row)
                                  .filter(([k]) => !k.startsWith('_'))
                                  .map(([k, v]) => (
                                    <td key={k} className="py-2 pr-3 font-mono text-slate-300">
                                      {String(v)}
                                    </td>
                                  ))}
                                <td className="py-2 font-mono text-amber-400">
                                  {row._anomaly_score != null
                                    ? Number(row._anomaly_score).toFixed(3)
                                    : '-'}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                )}
              </section>
            )}

            {activeTab === 'shap' && (
              <section className="space-y-4">
                <div className="flex items-center gap-4 flex-wrap">
                  <label className="text-slate-400 text-sm">
                    Colonne cible (optionnel)
                    <select
                      value={targetCol}
                      onChange={(e) => setTargetCol(e.target.value)}
                      className="ml-2 px-3 py-1.5 rounded bg-slate-800 border border-slate-600 text-white"
                    >
                      <option value="">— Aucune —</option>
                      {(summary?.numeric_columns || []).map((c) => (
                        <option key={c} value={c}>{c}</option>
                      ))}
                    </select>
                  </label>
                  <button
                    onClick={runShap}
                    disabled={shapLoading}
                    className="px-4 py-2 rounded-lg bg-brand-600 hover:bg-brand-500 text-white font-medium disabled:opacity-50"
                  >
                    {shapLoading ? 'Calcul…' : 'Calculer SHAP'}
                  </button>
                </div>
                {shapResult?.error && (
                  <p className="text-amber-400">{shapResult.error}</p>
                )}
                {shapResult && !shapResult.error && (
                  <div className="rounded-xl border border-slate-600/50 bg-slate-800/40 p-5 space-y-3">
                    <p className="text-slate-300">{shapResult.message}</p>
                    <ul className="space-y-1">
                      {(shapResult.importance || []).map(({ feature, importance }, i) => (
                        <li key={i} className="flex justify-between font-mono text-sm">
                          <span className="text-slate-300">{feature}</span>
                          <span className="text-brand-400">{importance}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </section>
            )}

            {activeTab === 'lime' && (
              <section className="space-y-4">
                <div className="flex items-center gap-4 flex-wrap">
                  <label className="text-slate-400 text-sm">
                    Colonne cible
                    <select
                      value={targetCol}
                      onChange={(e) => setTargetCol(e.target.value)}
                      className="ml-2 px-3 py-1.5 rounded bg-slate-800 border border-slate-600 text-white"
                    >
                      {(summary?.numeric_columns || []).map((c) => (
                        <option key={c} value={c}>{c}</option>
                      ))}
                    </select>
                  </label>
                  <label className="text-slate-400 text-sm">
                    Ligne (index)
                    <input
                      type="number"
                      min="0"
                      value={limeIndex}
                      onChange={(e) => setLimeIndex(Number(e.target.value))}
                      className="ml-2 w-24 px-2 py-1.5 rounded bg-slate-800 border border-slate-600 text-white"
                    />
                  </label>
                  <button
                    onClick={runLime}
                    disabled={limeLoading || !targetCol}
                    className="px-4 py-2 rounded-lg bg-brand-600 hover:bg-brand-500 text-white font-medium disabled:opacity-50"
                  >
                    {limeLoading ? 'Calcul…' : 'Explication LIME'}
                  </button>
                </div>
                {limeResult?.error && (
                  <p className="text-amber-400">{limeResult.error}</p>
                )}
                {limeResult && !limeResult.error && (
                  <div className="rounded-xl border border-slate-600/50 bg-slate-800/40 p-5 space-y-3">
                    <p className="text-slate-300">{limeResult.message}</p>
                    <ul className="space-y-1">
                      {(limeResult.explanation || []).map(({ feature, weight }, i) => (
                        <li key={i} className="flex justify-between font-mono text-sm">
                          <span className="text-slate-300">{feature}</span>
                          <span className={weight >= 0 ? 'text-emerald-400' : 'text-rose-400'}>
                            {weight}
                          </span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </section>
            )}
          </>
        )}
      </main>
    </div>
  )
}
