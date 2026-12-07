import { AlertCircle, BarChart3, CheckCircle2, HelpCircle, TrendingUp } from 'lucide-react'

function getVerdictHeading(status) {
  if (status === 'Ready for Scoping') return 'Strong Foundation'
  if (status === 'Needs Clarification') return 'Good Foundation'
  return 'Needs Discovery'
}

export function ReadinessCard({ analysis, isAnalyzing }) {
  const score = analysis ? analysis.summary.readiness_score : null
  const radius = 56
  const circumference = 2 * Math.PI * radius
  const dashOffset =
    score !== null ? circumference - (score / 100) * circumference : circumference

  return (
    <div className="editorial-card readiness-card">
      <div className="editorial-card-head">
        <div className="card-heading-wrap">
          <BarChart3 size={18} strokeWidth={1.8} className="card-heading-icon" />
          <h2 className="editorial-card-title">Brief Readiness</h2>
        </div>

        <span className="analysis-id-label">
          {analysis ? `Analysis #${analysis.analysis_id}` : 'Awaiting Brief'}
        </span>
      </div>

      <div className="readiness-body">
        <div className="readiness-donut-wrap">
          <svg
            className="readiness-donut-svg"
            viewBox="0 0 136 136"
            aria-label={
              score !== null ? `Readiness score ${score} percent` : 'No readiness score yet'
            }
          >
            <circle
              cx="68"
              cy="68"
              r={radius}
              fill="none"
              stroke="#EAE2D5"
              strokeWidth="11"
            />
            {score !== null && (
              <circle
                cx="68"
                cy="68"
                r={radius}
                fill="none"
                stroke="#F15D49"
                strokeWidth="11"
                strokeLinecap="round"
                strokeDasharray={circumference}
                strokeDashoffset={dashOffset}
                transform="rotate(-90 68 68)"
                style={{ transition: 'stroke-dashoffset 0.45s ease' }}
              />
            )}
          </svg>
          <div className="readiness-donut-center">
            <span className="readiness-percent">
              {isAnalyzing ? '…' : score !== null ? `${score}%` : '—'}
            </span>
            <span className="readiness-label">Readiness Score</span>
          </div>
        </div>

        <div className="readiness-copy">
          {analysis ? (
            <>
              <div className="readiness-verdict-row">
                <h3 className="readiness-verdict">
                  {getVerdictHeading(analysis.summary.readiness_status)}
                </h3>
                {analysis.score_delta_from_previous !== null &&
                  analysis.score_delta_from_previous !== undefined && (
                    <span className="readiness-delta-pill">
                      <TrendingUp size={11} />
                      {analysis.score_delta_from_previous >= 0
                        ? `+${analysis.score_delta_from_previous}`
                        : analysis.score_delta_from_previous}
                    </span>
                  )}
              </div>
              <p className="readiness-interpretation">
                {analysis.summary.score_explanation}
              </p>
            </>
          ) : (
            <>
              <h3 className="readiness-verdict verdict-muted">Ready to Evaluate</h3>
              <p className="readiness-interpretation">
                Submit a client brief or upload a document to score completeness, classify requirements, and identify missing details.
              </p>
            </>
          )}
        </div>
      </div>

      <div className="readiness-metrics-strip">
        <div className="readiness-metric">
          <span className="metric-icon-circle metric-confirmed">
            <CheckCircle2 size={15} strokeWidth={2} />
          </span>
          <div>
            <div className="metric-num">
              {analysis ? analysis.summary.confirmed_count : 0}
            </div>
            <div className="metric-lbl">Confirmed</div>
          </div>
        </div>

        <div className="readiness-metric">
          <span className="metric-icon-circle metric-unclear">
            <HelpCircle size={15} strokeWidth={2} />
          </span>
          <div>
            <div className="metric-num">
              {analysis ? analysis.summary.unclear_count : 0}
            </div>
            <div className="metric-lbl">Unclear</div>
          </div>
        </div>

        <div className="readiness-metric">
          <span className="metric-icon-circle metric-missing">
            <AlertCircle size={15} strokeWidth={2} />
          </span>
          <div>
            <div className="metric-num">
              {analysis ? analysis.summary.missing_count : 0}
            </div>
            <div className="metric-lbl">Missing</div>
          </div>
        </div>
      </div>
    </div>
  )
}
