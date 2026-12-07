import { useMemo, useState } from 'react'
import {
  ArrowLeft,
  Check,
  Copy,
  ListChecks,
  Loader2,
  Send,
  TrendingUp,
} from 'lucide-react'
import { formatQuestionsForClipboard } from '../utils/exportReport'

export function ClarificationWorkspace({
  analysis,
  isClarifying,
  onSubmitClarifications,
  onBackToWorkspace,
}) {
  const [draftAnswers, setDraftAnswers] = useState({})
  const [copiedId, setCopiedId] = useState(null)

  const pendingAnswerEntries = useMemo(() => {
    if (!analysis) return []
    const openIds = new Set(analysis.clarification_questions.map((q) => q.id))
    return Object.entries(draftAnswers)
      .filter(([qId, val]) => openIds.has(qId) && val.trim().length >= 2)
      .map(([question_id, answer]) => ({ question_id, answer: answer.trim() }))
  }, [analysis, draftAnswers])

  async function handleCopy(text, id) {
    try {
      await navigator.clipboard.writeText(text)
      setCopiedId(id)
      setTimeout(() => setCopiedId((prev) => (prev === id ? null : prev)), 1800)
    } catch {
      // Ignore clipboard failures
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (pendingAnswerEntries.length === 0 || isClarifying) return
    const ok = await onSubmitClarifications(pendingAnswerEntries)
    if (ok) {
      setDraftAnswers({})
    }
  }

  if (!analysis) {
    return (
      <div className="editorial-card empty-subpage-card">
        <ListChecks size={26} className="card-heading-icon" />
        <h2>No Active Brief Analysis</h2>
        <p>Analyze a client brief in the Workspace first to unlock interactive clarification questions.</p>
        <button type="button" className="btn-next-navy" onClick={onBackToWorkspace}>
          <ArrowLeft size={15} /> Return to Workspace
        </button>
      </div>
    )
  }

  return (
    <section className="subpage-stack" aria-label="Clarification workspace">
      <div className="subpage-toolbar">
        <button type="button" className="btn-editorial-outline" onClick={onBackToWorkspace}>
          <ArrowLeft size={15} />
          <span>Back to Workspace</span>
        </button>

        <div className="subpage-status-pills">
          <span className="editorial-meta-pill">#{analysis.analysis_id}</span>
          <span className="editorial-meta-pill">
            Readiness: <strong>{analysis.summary.readiness_score}%</strong>
          </span>
          {analysis.score_delta_from_previous !== null &&
            analysis.score_delta_from_previous !== undefined && (
              <span className="readiness-delta-pill">
                <TrendingUp size={12} />
                {analysis.score_delta_from_previous >= 0
                  ? `+${analysis.score_delta_from_previous}`
                  : analysis.score_delta_from_previous}{' '}
                pts
              </span>
            )}
          {analysis.clarification_round > 0 && (
            <span className="editorial-meta-pill pill-navy">
              Round {analysis.clarification_round}
            </span>
          )}
        </div>
      </div>

      <div className="editorial-card">
        <div className="editorial-card-head">
          <div className="card-heading-wrap">
            <ListChecks size={19} strokeWidth={1.8} className="card-heading-icon" />
            <div>
              <h2 className="editorial-card-title">Interactive Clarification Engine</h2>
              <p className="card-head-hint">
                Answer open client questions to promote items to Confirmed Requirements and update Readiness Score
              </p>
            </div>
          </div>

          {analysis.clarification_questions.length > 0 && (
            <button
              type="button"
              className="btn-editorial-outline"
              onClick={() => handleCopy(formatQuestionsForClipboard(analysis), 'all-questions')}
            >
              {copiedId === 'all-questions' ? <Check size={14} /> : <Copy size={14} />}
              <span>{copiedId === 'all-questions' ? 'Copied All' : 'Copy All Questions'}</span>
            </button>
          )}
        </div>

        {analysis.resolved_clarifications && analysis.resolved_clarifications.length > 0 && (
          <div className="editorial-resolved-box">
            <h3>Applied Clarifications ({analysis.resolved_clarifications.length})</h3>
            <ul className="editorial-resolved-list">
              {analysis.resolved_clarifications.map((item, idx) => (
                <li key={`${item.question_id}-${idx}`} className="editorial-resolved-item">
                  <span
                    className={`editorial-status-chip ${
                      item.resolution_status === 'resolved' ? 'chip-confirmed' : 'chip-unclear'
                    }`}
                  >
                    {item.resolution_status === 'resolved' ? 'Resolved' : 'Still Tentative'}
                  </span>
                  <div>
                    <div className="resolved-q-text">{item.question}</div>
                    <div className="resolved-a-text">
                      <strong>Answer:</strong> {item.answer} · <span>{item.resolution_note}</span>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        )}

        {analysis.clarification_questions.length === 0 ? (
          <div className="editorial-empty-box">
            All clarification questions for this brief have been resolved.
          </div>
        ) : (
          <form onSubmit={handleSubmit}>
            <ol className="editorial-questions-list">
              {analysis.clarification_questions.map((q) => (
                <li key={q.id} className="editorial-question-card">
                  <div className="question-card-top">
                    <div className="question-meta-row">
                      <code className="editorial-code-id">{q.id}</code>
                      <span className={`editorial-priority priority-${q.priority}`}>
                        {q.priority}
                      </span>
                      <span className="editorial-cat-chip">{q.category}</span>
                      <span className="question-source-note">
                        {q.source === 'unclear_requirement' ? 'Unclear Item' : 'Missing Gap'} ·{' '}
                        {q.related_item_id}
                      </span>
                    </div>
                    <button
                      type="button"
                      className="btn-icon-outline"
                      onClick={() => handleCopy(q.question, q.id)}
                      aria-label={`Copy question ${q.id}`}
                      title="Copy question"
                    >
                      {copiedId === q.id ? <Check size={14} /> : <Copy size={14} />}
                    </button>
                  </div>

                  <p className="editorial-question-prompt">{q.question}</p>

                  <input
                    type="text"
                    className="editorial-input"
                    placeholder="Enter client answer..."
                    aria-label={`Answer for ${q.id}`}
                    value={draftAnswers[q.id] || ''}
                    onChange={(e) =>
                      setDraftAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))
                    }
                    maxLength={2000}
                  />
                </li>
              ))}
            </ol>

            <div className="clarify-action-footer">
              <span className="card-head-hint">
                {pendingAnswerEntries.length} answer(s) ready to apply
              </span>
              <button
                type="submit"
                className="btn-next-navy"
                disabled={pendingAnswerEntries.length === 0 || isClarifying}
              >
                {isClarifying ? (
                  <>
                    <Loader2 size={15} className="spin" />
                    <span>Re-Analyzing…</span>
                  </>
                ) : (
                  <>
                    <Send size={15} />
                    <span>Apply Clarifications &amp; Re-Analyze ({pendingAnswerEntries.length})</span>
                  </>
                )}
              </button>
            </div>
          </form>
        )}
      </div>
    </section>
  )
}
