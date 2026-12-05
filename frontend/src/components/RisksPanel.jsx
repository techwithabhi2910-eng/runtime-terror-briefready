import { AlertOctagon, ShieldAlert } from 'lucide-react'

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

export function RisksPanel({ risks }) {
  return (
    <div className="card risks-card">
      <div className="section-head-row">
        <div className="section-title-group risk-title-accent">
          <AlertOctagon size={20} />
          <div>
            <h3>Explainable Risk &amp; Conflict Detection</h3>
            <p>
              Every risk links directly to brief evidence or explicitly labels missing discovery gaps
            </p>
          </div>
        </div>
        <span className="count-badge">{risks.length} flagged</span>
      </div>

      {risks.length === 0 ? (
        <div className="empty-column">
          No conflicts or risks match the current view.
        </div>
      ) : (
        <div className="risks-grid">
          {risks.map((risk) => (
            <article key={risk.id} className="risk-item-card">
              <div className="req-item-top">
                <span className="req-id">{risk.id}</span>
                <span className="req-category">
                  {RISK_TYPE_LABELS[risk.risk_type] || risk.risk_type}
                </span>
                <span className={`evidence-badge evidence-${risk.evidence_type}`}>
                  {EVIDENCE_TYPE_LABELS[risk.evidence_type] || risk.evidence_type}
                </span>
                <span className={`badge badge-priority-${risk.severity}`}>
                  {risk.severity}
                </span>
              </div>

              <h4 className="req-item-title">{risk.title}</h4>
              <p className="req-rationale">{risk.explanation}</p>

              <ul className="risk-evidence-list">
                {risk.evidence.map((ev, idx) => (
                  <li key={`${risk.id}-ev-${idx}`}>
                    <ShieldAlert size={13} />
                    <span>{ev}</span>
                  </li>
                ))}
              </ul>

              <div className="mitigation-box">
                <strong>Mitigation:</strong> {risk.mitigation}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
