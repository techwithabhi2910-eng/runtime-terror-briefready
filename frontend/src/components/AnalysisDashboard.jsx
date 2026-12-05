import { useMemo, useState } from 'react'
import {
  AlertOctagon,
  AlertTriangle,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  Download,
  FileCode,
  HelpCircle,
  ListChecks,
  Loader2,
  Search,
  Send,
  ShieldAlert,
  TrendingUp,
} from 'lucide-react'
import { formatQuestionsForClipboard } from '../utils/exportReport'
import { BlueprintPanel } from './BlueprintPanel'
import { RisksPanel } from './RisksPanel'

const FILTER_TABS = [
  { id: 'all', label: 'All Sections' },
  { id: 'confirmed', label: 'Confirmed' },
  { id: 'unclear', label: 'Unclear' },
  { id: 'missing', label: 'Missing' },
  { id: 'risks', label: 'Risks & Conflicts' },
  { id: 'questions', label: 'Clarify' },
  { id: 'blueprint', label: 'Blueprint' },
]

function getReadinessTone(score) {
  if (score >= 80) return 'tone-good'
  if (score >= 55) return 'tone-warn'
  return 'tone-risk'
}

export function AnalysisDashboard({
  analysis,
  onExportMarkdown,
  onExportJson,
  onSubmitClarifications,
  isClarifying,
  blueprint,
  isGeneratingBlueprint,
  blueprintError,
  onGenerateBlueprint,
}) {
  const [activeTab, setActiveTab] = useState('all')
  const [searchQuery, setSearchQuery] = useState('')
  const [copiedId, setCopiedId] = useState(null)
  const [draftAnswers, setDraftAnswers] = useState({})

  const query = searchQuery.trim().toLowerCase()

  const filteredConfirmed = useMemo(() => {
    if (!query) return analysis.confirmed_requirements
    return analysis.confirmed_requirements.filter((item) =>
      `${item.id} ${item.title} ${item.description} ${item.category} ${item.rationale}`
        .toLowerCase()
        .includes(query)
    )
  }, [analysis.confirmed_requirements, query])

  const filteredUnclear = useMemo(() => {
    if (!query) return analysis.unclear_requirements
    return analysis.unclear_requirements.filter((item) =>
      `${item.id} ${item.title} ${item.description} ${item.category} ${item.ambiguity_reason} ${item.clarification_question}`
        .toLowerCase()
        .includes(query)
    )
  }, [analysis.unclear_requirements, query])

  const filteredMissing = useMemo(() => {
    if (!query) return analysis.missing_requirements
    return analysis.missing_requirements.filter((item) =>
      `${item.id} ${item.title} ${item.category} ${item.why_it_matters} ${item.clarification_question}`
        .toLowerCase()
        .includes(query)
    )
  }, [analysis.missing_requirements, query])

  const filteredRisks = useMemo(() => {
    const items = analysis.risks || []
    if (!query) return items
    return items.filter((item) =>
      `${item.id} ${item.title} ${item.risk_type} ${item.explanation} ${item.mitigation} ${item.evidence.join(' ')}`
        .toLowerCase()
        .includes(query)
    )
  }, [analysis.risks, query])

  const filteredQuestions = useMemo(() => {
    if (!query) return analysis.clarification_questions
    return analysis.clarification_questions.filter((item) =>
      `${item.id} ${item.question} ${item.category} ${item.priority}`
        .toLowerCase()
        .includes(query)
    )
  }, [analysis.clarification_questions, query])

  const pendingAnswerEntries = useMemo(() => {
    const openIds = new Set(analysis.clarification_questions.map((q) => q.id))
    return Object.entries(draftAnswers)
      .filter(([qId, val]) => openIds.has(qId) && val.trim().length >= 2)
      .map(([question_id, answer]) => ({ question_id, answer: answer.trim() }))
  }, [analysis.clarification_questions, draftAnswers])

  async function handleCopy(text, id) {
    try {
      await navigator.clipboard.writeText(text)
      setCopiedId(id)
      setTimeout(() => setCopiedId((prev) => (prev === id ? null : prev)), 1800)
    } catch {
      // Clipboard API may fail in restricted frames; ignore silently
    }
  }

  async function handleClarifySubmit(event) {
    event.preventDefault()
    if (pendingAnswerEntries.length === 0 || isClarifying) return
    const ok = await onSubmitClarifications(pendingAnswerEntries)
    if (ok) {
      setDraftAnswers({})
    }
  }

  const { summary, engine, source } = analysis
  const scoreTone = getReadinessTone(summary.readiness_score)

  const showConfirmed = activeTab === 'all' || activeTab === 'confirmed'
  const showUnclear = activeTab === 'all' || activeTab === 'unclear'
  const showMissing = activeTab === 'all' || activeTab === 'missing'
  const showRisks = activeTab === 'all' || activeTab === 'risks'
  const showQuestions = activeTab === 'all' || activeTab === 'questions'
  const showBlueprint = activeTab === 'all' || activeTab === 'blueprint'

  return (
    <section className="results-section" aria-label="Requirement analysis results">
      {/* Overview Header Card */}
      <div className="card summary-card">
        <div className="summary-top">
          <div className="summary-title-block">
            <div className="summary-meta-pills">
              <span className="meta-pill">{analysis.analysis_id}</span>
              <span className="meta-pill">
                <Clock size={12} />
                {engine.analysis_time_ms} ms
              </span>
              <span className="meta-pill">
                {source.source_type === 'file'
                  ? `File: ${source.filename}`
                  : `${summary.word_count} words · ${summary.clause_count} clauses`}
              </span>
              {analysis.clarification_round > 0 && (
                <span className="meta-pill meta-pill-round">
                  Clarification Round {analysis.clarification_round}
                </span>
              )}
            </div>
            <h2 className="summary-project-title">{analysis.project_name}</h2>
            {analysis.client_name && (
              <p className="summary-client">Client: {analysis.client_name}</p>
            )}
            <p className="summary-explanation">{summary.score_explanation}</p>
          </div>

          <div className={`readiness-gauge ${scoreTone}`}>
            <div className="gauge-score-row">
              <span className="gauge-score">{summary.readiness_score}</span>
              <span className="gauge-max">/100</span>
              {analysis.score_delta_from_previous !== null &&
                analysis.score_delta_from_previous !== undefined && (
                  <span
                    className={`score-delta ${
                      analysis.score_delta_from_previous >= 0 ? 'delta-up' : 'delta-flat'
                    }`}
                  >
                    <TrendingUp size={12} />
                    {analysis.score_delta_from_previous >= 0
                      ? `+${analysis.score_delta_from_previous}`
                      : analysis.score_delta_from_previous}{' '}
                    pts
                  </span>
                )}
            </div>
            <div className="gauge-bar-track" aria-hidden="true">
              <div
                className="gauge-bar-fill"
                style={{ width: `${summary.readiness_score}%` }}
              />
            </div>
            <span className="gauge-status">{summary.readiness_status}</span>
          </div>
        </div>

        <div className="kpi-grid kpi-grid-five">
          <div className="kpi-card kpi-confirmed">
            <div className="kpi-head">
              <CheckCircle2 size={18} />
              <span>Confirmed</span>
            </div>
            <div className="kpi-value">{summary.confirmed_count}</div>
            <p className="kpi-hint">Explicit or clarified scope</p>
          </div>

          <div className="kpi-card kpi-unclear">
            <div className="kpi-head">
              <AlertTriangle size={18} />
              <span>Unclear</span>
            </div>
            <div className="kpi-value">{summary.unclear_count}</div>
            <p className="kpi-hint">Ambiguous or underspecified</p>
          </div>

          <div className="kpi-card kpi-missing">
            <div className="kpi-head">
              <ShieldAlert size={18} />
              <span>Missing</span>
            </div>
            <div className="kpi-value">{summary.missing_count}</div>
            <p className="kpi-hint">Omitted discovery areas</p>
          </div>

          <div className="kpi-card kpi-risks">
            <div className="kpi-head">
              <AlertOctagon size={18} />
              <span>Risks</span>
            </div>
            <div className="kpi-value">{summary.risk_count ?? (analysis.risks || []).length}</div>
            <p className="kpi-hint">Conflicts &amp; gap exposures</p>
          </div>

          <div className="kpi-card kpi-questions">
            <div className="kpi-head">
              <HelpCircle size={18} />
              <span>Questions</span>
            </div>
            <div className="kpi-value">{summary.question_count}</div>
            <p className="kpi-hint">Open for client answers</p>
          </div>
        </div>

        {(summary.detected_domains.length > 0 || summary.covered_dimensions.length > 0) && (
          <div className="coverage-strip">
            {summary.detected_domains.length > 0 && (
              <div className="tag-group">
                <span className="tag-group-label">Detected Domains:</span>
                {summary.detected_domains.map((domain) => (
                  <span key={domain} className="tag-chip">
                    {domain}
                  </span>
                ))}
              </div>
            )}
            {summary.covered_dimensions.length > 0 && (
              <div className="tag-group">
                <span className="tag-group-label">Covered Dimensions:</span>
                {summary.covered_dimensions.map((dim) => (
                  <span key={dim} className="tag-chip tag-chip-covered">
                    {dim}
                  </span>
                ))}
              </div>
            )}
            {summary.extracted_facts &&
              (summary.extracted_facts.budgets?.length > 0 ||
                summary.extracted_facts.deadlines?.length > 0 ||
                summary.extracted_facts.payment_providers?.length > 0) && (
                <div className="tag-group">
                  <span className="tag-group-label">Extracted Facts:</span>
                  {summary.extracted_facts.budgets?.map((b) => (
                    <span key={`b-${b}`} className="tag-chip tag-chip-covered">
                      Budget: {b}
                    </span>
                  ))}
                  {summary.extracted_facts.deadlines?.map((d) => (
                    <span key={`d-${d}`} className="tag-chip tag-chip-covered">
                      Deadline: {d}
                    </span>
                  ))}
                  {summary.extracted_facts.payment_providers?.map((p) => (
                    <span key={`p-${p}`} className="tag-chip">
                      Payments: {p}
                    </span>
                  ))}
                  {summary.extracted_facts.user_volumes?.map((u) => (
                    <span key={`u-${u}`} className="tag-chip">
                      Scale: {u}
                    </span>
                  ))}
                </div>
              )}
          </div>
        )}
      </div>

      {/* Filter & Export Bar */}
      <div className="toolbar-row">
        <div className="filter-tabs" role="tablist" aria-label="Filter requirement sections">
          {FILTER_TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={activeTab === tab.id}
              className={`filter-tab ${activeTab === tab.id ? 'active' : ''}`}
              onClick={() => setActiveTab(tab.id)}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="toolbar-right">
          <div className="search-box">
            <Search size={14} className="search-icon" />
            <input
              type="search"
              className="search-input"
              placeholder="Filter requirements, risks, or questions..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>

          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onExportMarkdown}
          >
            <Download size={14} />
            <span>Markdown</span>
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onExportJson}
          >
            <FileCode size={14} />
            <span>JSON</span>
          </button>
        </div>
      </div>

      {/* Three-Category Requirement Columns */}
      {(showConfirmed || showUnclear || showMissing) && (
        <div
          className={`requirements-columns ${
            activeTab !== 'all' ? 'single-column' : ''
          }`}
        >
          {showConfirmed && (
            <div className="req-column col-confirmed">
              <div className="column-header">
                <div className="column-title-wrap">
                  <CheckCircle2 size={18} />
                  <h3>Confirmed Requirements</h3>
                </div>
                <span className="count-badge">{filteredConfirmed.length}</span>
              </div>

              {filteredConfirmed.length === 0 ? (
                <div className="empty-column">
                  No confirmed requirements match the current view.
                </div>
              ) : (
                <div className="req-list">
                  {filteredConfirmed.map((item) => (
                    <article key={item.id} className="req-item-card">
                      <div className="req-item-top">
                        <span className="req-id">{item.id}</span>
                        <span className="req-category">{item.category}</span>
                        {item.requirement_kind === 'constraint' && (
                          <span className="source-chip">Constraint</span>
                        )}
                        <span className={`badge badge-${item.confidence}`}>
                          {item.confidence} confidence
                        </span>
                      </div>
                      <h4 className="req-item-title">{item.title}</h4>
                      <blockquote className="req-evidence">“{item.evidence}”</blockquote>
                      <p className="req-rationale">{item.rationale}</p>
                    </article>
                  ))}
                </div>
              )}
            </div>
          )}

          {showUnclear && (
            <div className="req-column col-unclear">
              <div className="column-header">
                <div className="column-title-wrap">
                  <AlertTriangle size={18} />
                  <h3>Unclear Requirements</h3>
                </div>
                <span className="count-badge">{filteredUnclear.length}</span>
              </div>

              {filteredUnclear.length === 0 ? (
                <div className="empty-column">
                  No unclear or ambiguous items match the current view.
                </div>
              ) : (
                <div className="req-list">
                  {filteredUnclear.map((item) => (
                    <article key={item.id} className="req-item-card">
                      <div className="req-item-top">
                        <span className="req-id">{item.id}</span>
                        <span className="req-category">{item.category}</span>
                        <span className={`badge badge-priority-${item.impact}`}>
                          {item.impact} impact
                        </span>
                      </div>
                      <h4 className="req-item-title">{item.title}</h4>
                      <blockquote className="req-evidence">“{item.evidence}”</blockquote>
                      <p className="req-rationale">{item.ambiguity_reason}</p>
                      <div className="inline-question">
                        <strong>Ask client:</strong> {item.clarification_question}
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </div>
          )}

          {showMissing && (
            <div className="req-column col-missing">
              <div className="column-header">
                <div className="column-title-wrap">
                  <ShieldAlert size={18} />
                  <h3>Missing Requirements</h3>
                </div>
                <span className="count-badge">{filteredMissing.length}</span>
              </div>

              {filteredMissing.length === 0 ? (
                <div className="empty-column">
                  No missing discovery dimensions match the current view.
                </div>
              ) : (
                <div className="req-list">
                  {filteredMissing.map((item) => (
                    <article key={item.id} className="req-item-card">
                      <div className="req-item-top">
                        <span className="req-id">{item.id}</span>
                        <span className="req-category">{item.category}</span>
                        <span className={`badge badge-priority-${item.priority}`}>
                          {item.priority}
                        </span>
                      </div>
                      <h4 className="req-item-title">{item.title}</h4>
                      <p className="req-rationale">{item.why_it_matters}</p>
                      <div className="inline-question">
                        <strong>Ask client:</strong> {item.clarification_question}
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Phase B: Explainable Risk & Conflict Detection */}
      {showRisks && <RisksPanel risks={filteredRisks} />}

      {/* Phase A: Interactive Requirement Clarification Engine */}
      {showQuestions && (
        <div className="card questions-card">
          <div className="questions-header">
            <div className="questions-title-wrap">
              <ListChecks size={20} />
              <div>
                <h3>Interactive Requirement Clarification Engine</h3>
                <p>
                  Enter stakeholder answers below and apply them to resolve open items, update risks, and recalculate Readiness Score
                </p>
              </div>
            </div>

            {analysis.clarification_questions.length > 0 && (
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() =>
                  handleCopy(formatQuestionsForClipboard(analysis), 'all-questions')
                }
              >
                {copiedId === 'all-questions' ? (
                  <>
                    <Check size={14} />
                    <span>Copied All</span>
                  </>
                ) : (
                  <>
                    <Copy size={14} />
                    <span>Copy All Questions</span>
                  </>
                )}
              </button>
            )}
          </div>

          {analysis.resolved_clarifications &&
            analysis.resolved_clarifications.length > 0 && (
              <div className="resolved-log">
                <h4>
                  Applied Clarifications ({analysis.resolved_clarifications.length})
                </h4>
                <ul className="resolved-list">
                  {analysis.resolved_clarifications.map((item, idx) => (
                    <li key={`${item.question_id}-${idx}`} className="resolved-item">
                      <span
                        className={`badge ${
                          item.resolution_status === 'resolved'
                            ? 'badge-high'
                            : 'badge-priority-high'
                        }`}
                      >
                        {item.resolution_status === 'resolved'
                          ? 'Resolved'
                          : 'Still Tentative'}
                      </span>
                      <div>
                        <div className="resolved-q">{item.question}</div>
                        <div className="resolved-a">
                          <strong>Answer:</strong> {item.answer} —{' '}
                          <span>{item.resolution_note}</span>
                        </div>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            )}

          {filteredQuestions.length === 0 ? (
            <div className="empty-column">
              All open clarification questions have been resolved or filtered out.
            </div>
          ) : (
            <form onSubmit={handleClarifySubmit}>
              <ol className="questions-list">
                {filteredQuestions.map((q) => (
                  <li key={q.id} className="question-row question-interactive">
                    <div className="question-main">
                      <div className="question-top-bar">
                        <div className="question-badges">
                          <span className="req-id">{q.id}</span>
                          <span className={`badge badge-priority-${q.priority}`}>
                            {q.priority}
                          </span>
                          <span className="req-category">{q.category}</span>
                          <span className="source-chip">
                            {q.source === 'unclear_requirement'
                              ? 'From Unclear Item'
                              : 'From Missing Gap'}{' '}
                            · {q.related_item_id}
                          </span>
                        </div>
                        <button
                          type="button"
                          className="btn-icon"
                          title="Copy question"
                          onClick={() => handleCopy(q.question, q.id)}
                          aria-label={`Copy question ${q.id}`}
                        >
                          {copiedId === q.id ? <Check size={15} /> : <Copy size={15} />}
                        </button>
                      </div>

                      <p className="question-text">{q.question}</p>

                      <input
                        type="text"
                        className="text-input clarify-input"
                        placeholder="Type stakeholder answer to resolve this item..."
                        aria-label={`Answer for ${q.id}`}
                        value={draftAnswers[q.id] || ''}
                        onChange={(e) =>
                          setDraftAnswers((prev) => ({
                            ...prev,
                            [q.id]: e.target.value,
                          }))
                        }
                        maxLength={2000}
                      />
                    </div>
                  </li>
                ))}
              </ol>

              <div className="clarify-submit-bar">
                <span className="char-counter">
                  {pendingAnswerEntries.length} answer(s) ready to apply
                </span>
                <button
                  type="submit"
                  className="btn btn-primary"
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
                      <span>
                        Apply Clarifications &amp; Re-Analyze ({pendingAnswerEntries.length})
                      </span>
                    </>
                  )}
                </button>
              </div>
            </form>
          )}
        </div>
      )}

      {/* Phase C: Automated Project Blueprint Generator */}
      {showBlueprint && (
        <BlueprintPanel
          analysisId={analysis.analysis_id}
          blueprint={blueprint}
          isGenerating={isGeneratingBlueprint}
          errorMessage={blueprintError}
          onGenerateBlueprint={onGenerateBlueprint}
        />
      )}
    </section>
  )
}
