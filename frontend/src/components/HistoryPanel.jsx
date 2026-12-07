import { ArrowRight, Clock, Trash2 } from 'lucide-react'

export function HistoryPanel({ history, activeAnalysisId, onSelectEntry, onClearHistory, onGoToWorkspace }) {
  return (
    <section className="subpage-stack" aria-label="Analysis history">
      <div className="editorial-card">
        <div className="editorial-card-head">
          <div className="card-heading-wrap">
            <Clock size={19} strokeWidth={1.8} className="card-heading-icon" />
            <div>
              <h2 className="editorial-card-title">Analysis History</h2>
              <p className="card-head-hint">
                Recent client brief analyses saved in this browser session
              </p>
            </div>
          </div>

          {history.length > 0 && (
            <button type="button" className="btn-editorial-outline" onClick={onClearHistory}>
              <Trash2 size={14} />
              <span>Clear History</span>
            </button>
          )}
        </div>

        {history.length === 0 ? (
          <div className="editorial-empty-box">
            <p>No analyses recorded in this browser session yet.</p>
            <button
              type="button"
              className="btn-editorial-coral"
              style={{ marginTop: 12 }}
              onClick={onGoToWorkspace}
            >
              <span>Analyze a Brief</span>
              <ArrowRight size={14} />
            </button>
          </div>
        ) : (
          <div className="history-list">
            {history.map((entry) => {
              const isCurrent = entry.analysis.analysis_id === activeAnalysisId
              const { summary } = entry.analysis
              return (
                <article
                  key={`${entry.analysis.analysis_id}-${entry.savedAt}`}
                  className={`history-row ${isCurrent ? 'history-current' : ''}`}
                >
                  <div className="history-info">
                    <div className="subpage-status-pills">
                      <code className="editorial-code-id">#{entry.analysis.analysis_id}</code>
                      <span className="editorial-cat-chip">
                        {summary.readiness_score}% · {summary.readiness_status}
                      </span>
                      {entry.analysis.clarification_round > 0 && (
                        <span className="editorial-meta-pill">
                          Round {entry.analysis.clarification_round}
                        </span>
                      )}
                      {entry.blueprint && (
                        <span className="editorial-status-chip chip-confirmed">Blueprint Ready</span>
                      )}
                    </div>
                    <h3 className="editorial-subcard-title">{entry.analysis.project_name}</h3>
                    <p className="editorial-body-muted">
                      Confirmed: {summary.confirmed_count} · Unclear: {summary.unclear_count} ·
                      Missing: {summary.missing_count} · Risks: {summary.risk_count ?? 0} ·{' '}
                      {new Date(entry.savedAt).toLocaleString()}
                    </p>
                  </div>

                  <button
                    type="button"
                    className={isCurrent ? 'btn-next-navy' : 'btn-editorial-outline'}
                    onClick={() => onSelectEntry(entry)}
                  >
                    <span>{isCurrent ? 'Active in Workspace' : 'Open in Workspace'}</span>
                    <ArrowRight size={14} />
                  </button>
                </article>
              )
            })}
          </div>
        )}
      </div>
    </section>
  )
}
