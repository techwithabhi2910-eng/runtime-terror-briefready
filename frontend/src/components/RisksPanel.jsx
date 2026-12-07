import { AlertOctagon, ArrowLeft, ShieldAlert } from 'lucide-react'

const RISK_TYPE_LABELS = {
  conflict: 'Conflict',
  security_risk: 'Security Risk',
  delivery_risk: 'Delivery Risk',
  scope_risk: 'Scope Risk',
  technical_risk: 'Technical Risk',
}

const EVIDENCE_TYPE_LABELS = {
  brief_evidence: 'Brief Evidence',
  potential_gap: 'Potential Gap',
  conflict_pair: 'Conflict Pair',
}

export function RisksPanel({ analysis, onBackToWorkspace }) {
  if (!analysis) {
    return (
      <div className="editorial-card empty-subpage-card">
        <AlertOctagon size={26} className="card-heading-icon" />
        <h2>No Risk Assessment Available</h2>
        <p>Analyze a brief in the Workspace to inspect explainable conflicts and gap exposures.</p>
        <button type="button" className="btn-next-navy" onClick={onBackToWorkspace}>
          <ArrowLeft size={15} /> Return to Workspace
        </button>
      </div>
    )
  }

  const risks = analysis.risks || []

  return (
    <section className="subpage-stack" aria-label="Explainable risk assessment">
      <div className="subpage-toolbar">
        <button type="button" className="btn-editorial-outline" onClick={onBackToWorkspace}>
          <ArrowLeft size={15} />
          <span>Back to Workspace</span>
        </button>
        <div className="subpage-status-pills">
          <span className="editorial-meta-pill">#{analysis.analysis_id}</span>
          <span className="editorial-meta-pill">{risks.length} Risk(s) Flagged</span>
        </div>
      </div>

      <div className="editorial-card">
        <div className="editorial-card-head">
          <div className="card-heading-wrap">
            <AlertOctagon size={19} strokeWidth={1.8} className="card-heading-icon" />
            <div>
              <h2 className="editorial-card-title">Explainable Risk &amp; Conflict Detection</h2>
              <p className="card-head-hint">
                Every risk links directly to brief evidence or explicitly labels missing discovery gaps
              </p>
            </div>
          </div>
          <span className="req-count-pill pill-missing">{risks.length}</span>
        </div>

        {risks.length === 0 ? (
          <div className="editorial-empty-box">
            No conflicts or high-exposure risks are currently flagged for this brief.
          </div>
        ) : (
          <div className="editorial-risks-grid">
            {risks.map((risk) => (
              <article key={risk.id} className="editorial-risk-card">
                <div className="question-meta-row">
                  <code className="editorial-code-id">{risk.id}</code>
                  <span className="editorial-cat-chip">
                    {RISK_TYPE_LABELS[risk.risk_type] || risk.risk_type}
                  </span>
                  <span className={`editorial-status-chip chip-${risk.evidence_type}`}>
                    {EVIDENCE_TYPE_LABELS[risk.evidence_type] || risk.evidence_type}
                  </span>
                  <span className={`editorial-priority priority-${risk.severity}`}>
                    {risk.severity}
                  </span>
                </div>

                <h3 className="editorial-subcard-title">{risk.title}</h3>
                <p className="editorial-body-muted">{risk.explanation}</p>

                <ul className="editorial-evidence-list">
                  {risk.evidence.map((ev, idx) => (
                    <li key={`${risk.id}-ev-${idx}`}>
                      <ShieldAlert size={13} />
                      <span>{ev}</span>
                    </li>
                  ))}
                </ul>

                <div className="editorial-mitigation-box">
                  <strong>Mitigation:</strong> {risk.mitigation}
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </section>
  )
}
