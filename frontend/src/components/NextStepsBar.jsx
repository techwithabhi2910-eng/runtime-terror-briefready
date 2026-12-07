import { Download, Layers, Loader2, MessageSquare, Shield, Target } from 'lucide-react'

export function NextStepsBar({
  analysis,
  isGeneratingBlueprint,
  onOpenClarifications,
  onOpenRisks,
  onGenerateAndOpenBlueprint,
  onExportReport,
}) {
  const questionCount = analysis ? analysis.summary.question_count : 0
  const riskCount = analysis ? analysis.summary.risk_count ?? (analysis.risks || []).length : 0
  const disabled = !analysis

  return (
    <section className="next-steps-bar" aria-label="Next steps">
      <div className="next-steps-label">
        <Target size={19} strokeWidth={2} className="next-steps-icon" />
        <span>Next Steps</span>
      </div>

      <div className="next-steps-divider" aria-hidden="true" />

      <div className="next-steps-actions">
        <button
          type="button"
          className="btn-next-navy"
          onClick={onOpenClarifications}
          disabled={disabled}
        >
          <MessageSquare size={15} />
          <span>
            Answer Clarifications{analysis ? ` (${questionCount})` : ''}
          </span>
        </button>

        <button
          type="button"
          className="btn-editorial-outline"
          onClick={onOpenRisks}
          disabled={disabled}
        >
          <Shield size={15} />
          <span>View Risks{analysis ? ` (${riskCount})` : ''}</span>
        </button>

        <button
          type="button"
          className="btn-editorial-outline"
          onClick={onGenerateAndOpenBlueprint}
          disabled={disabled || isGeneratingBlueprint}
        >
          {isGeneratingBlueprint ? (
            <Loader2 size={15} className="spin" />
          ) : (
            <Layers size={15} />
          )}
          <span>{isGeneratingBlueprint ? 'Generating…' : 'Generate Blueprint'}</span>
        </button>

        <button
          type="button"
          className="btn-editorial-outline"
          onClick={onExportReport}
          disabled={disabled}
        >
          <Download size={15} />
          <span>Export Report</span>
        </button>
      </div>
    </section>
  )
}
