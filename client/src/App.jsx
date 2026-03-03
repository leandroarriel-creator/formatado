/**
 * App.jsx – Componente principal do Formatador para Anki
 *
 * Funcionalidades:
 *  - Modo automático (detecta Pergunta:/Resposta:) e manual (por parágrafo)
 *  - Escolha de delimitador (ponto-e-vírgula ou vírgula)
 *  - Campo opcional de Tag Anki
 *  - Preview da tabela antes de baixar
 *  - Download do arquivo flashcards.csv
 */
import { useState } from 'react'
import './index.css'

// URL base da API — em produção, defina VITE_API_URL no .env do client
const API_BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:3001'

/** Monta o CSV localmente para o preview sem bater na API */
function buildLocalPreview(text, mode, delimiter, tag) {
  const lines = []

  if (mode === 'automatic') {
    const blocks = text.split(/\n{2,}/)
    for (const block of blocks) {
      const trimmed = block.trim()
      if (!trimmed) continue
      const frontMatch = trimmed.match(
        /(?:^|\n)[ \t]*(?:pergunta|p|question|q|front|frente)\s*:\s*(.*?)(?=\n[ \t]*(?:resposta|r|answer|a|back|verso)\s*:|$)/is
      )
      const backMatch = trimmed.match(
        /(?:^|\n)[ \t]*(?:resposta|r|answer|a|back|verso)\s*:\s*([\s\S]+?)$/is
      )
      if (frontMatch || backMatch) {
        lines.push({
          front: frontMatch ? frontMatch[1].trim() : trimmed,
          back: backMatch ? backMatch[1].trim() : '',
          tag,
        })
      } else {
        lines.push({ front: trimmed, back: '', tag })
      }
    }
  } else {
    text.split(/\n{2,}/).filter(Boolean).forEach((p) =>
      lines.push({ front: p.trim(), back: '', tag })
    )
  }

  return lines
}

export default function App() {
  const [text, setText] = useState('')
  const [mode, setMode] = useState('manual')
  const [delimiter, setDelimiter] = useState(';')
  const [tag, setTag] = useState('')
  const [loading, setLoading] = useState(false)
  const [status, setStatus] = useState(null)   // { type: 'error'|'success', msg }
  const [preview, setPreview] = useState(null) // array de cards

  /** Gera preview local sem chamar a API */
  function handlePreview() {
    if (!text.trim()) {
      setStatus({ type: 'error', msg: 'Cole algum texto antes de visualizar o preview.' })
      return
    }
    const cards = buildLocalPreview(text.trim(), mode, delimiter, tag)
    setPreview(cards)
    setStatus({ type: 'success', msg: `${cards.length} flashcard(s) detectado(s).` })
  }

  /** Envia para a API e dispara o download */
  async function handleDownload() {
    if (!text.trim()) {
      setStatus({ type: 'error', msg: 'Cole algum texto antes de gerar o CSV.' })
      return
    }

    setLoading(true)
    setStatus(null)

    try {
      const response = await fetch(`${API_BASE}/api/generate-csv`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, mode, delimiter, tag }),
      })

      if (!response.ok) {
        const { error } = await response.json().catch(() => ({}))
        throw new Error(error || `Erro ${response.status}`)
      }

      // Dispara o download via Blob
      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'flashcards.csv'
      a.click()
      URL.revokeObjectURL(url)

      setStatus({ type: 'success', msg: 'Arquivo flashcards.csv baixado com sucesso!' })
    } catch (err) {
      setStatus({ type: 'error', msg: err.message })
    } finally {
      setLoading(false)
    }
  }

  function handleClear() {
    setText('')
    setPreview(null)
    setStatus(null)
  }

  return (
    <main className="app">
      <header>
        <h1>🃏 Formatador para Anki</h1>
        <p>Cole seu texto, escolha o modo e baixe o CSV pronto para importar.</p>
      </header>

      {/* ── Texto de entrada ───────────────────── */}
      <section className="section">
        <h2>Texto de entrada</h2>
        <textarea
          placeholder={
            mode === 'automatic'
              ? 'Pergunta: O que é osmose?\nResposta: Difusão de água através de membrana semipermeável.\n\nPergunta: ...\nResposta: ...'
              : 'Cole seus parágrafos aqui. Cada bloco separado por linha em branco\nvirará um flashcard.'
          }
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
      </section>

      {/* ── Opções ─────────────────────────────── */}
      <section className="section">
        <h2>Opções</h2>
        <div className="options-grid">
          <div className="option-group">
            <label htmlFor="mode">Modo de processamento</label>
            <select id="mode" value={mode} onChange={(e) => setMode(e.target.value)}>
              <option value="manual">Manual (por parágrafo)</option>
              <option value="automatic">Automático (Pergunta/Resposta)</option>
            </select>
          </div>

          <div className="option-group">
            <label htmlFor="delimiter">Delimitador</label>
            <select id="delimiter" value={delimiter} onChange={(e) => setDelimiter(e.target.value)}>
              <option value=";">Ponto e vírgula ( ; )</option>
              <option value=",">Vírgula ( , )</option>
            </select>
          </div>

          <div className="option-group">
            <label htmlFor="tag">Tag Anki (opcional)</label>
            <input
              id="tag"
              type="text"
              placeholder="ex: Biologia::Célula"
              value={tag}
              onChange={(e) => setTag(e.target.value)}
            />
          </div>
        </div>
      </section>

      {/* ── Ações ──────────────────────────────── */}
      <section className="section">
        <div className="btn-row">
          <button className="btn-secondary" onClick={handlePreview} disabled={loading}>
            👁 Visualizar preview
          </button>
          <button className="btn-primary" onClick={handleDownload} disabled={loading}>
            {loading && <span className="spinner" />}
            {loading ? 'Gerando…' : '⬇ Baixar flashcards.csv'}
          </button>
          <button className="btn-secondary" onClick={handleClear} disabled={loading}>
            🗑 Limpar
          </button>
        </div>

        {status && (
          <div className={`status-msg ${status.type === 'error' ? 'status-error' : 'status-success'}`}>
            {status.msg}
          </div>
        )}
      </section>

      {/* ── Preview ────────────────────────────── */}
      {preview && preview.length > 0 && (
        <section className="section">
          <h2>Preview</h2>
          <div className="preview-table-wrap">
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Frente</th>
                  <th>Verso</th>
                  {tag && <th>Tag</th>}
                </tr>
              </thead>
              <tbody>
                {preview.slice(0, 50).map((card, i) => (
                  <tr key={i}>
                    <td>{i + 1}</td>
                    <td>{card.front}</td>
                    <td>{card.back || <em style={{ color: 'var(--muted)' }}>vazio</em>}</td>
                    {tag && <td>{card.tag}</td>}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="preview-count">
            {preview.length > 50
              ? `Mostrando 50 de ${preview.length} flashcards.`
              : `${preview.length} flashcard(s) no total.`}
          </p>
        </section>
      )}
    </main>
  )
}

