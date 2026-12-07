import { useState } from 'react'
import { ArrowLeft, Check, Copy, Download, FileCode, FileText, Layers, Loader2 } from 'lucide-react'
import {
  buildMarkdownReport,
  exportBlueprintMarkdown,
  exportJsonReport,
  exportMarkdownReport,
  formatQuestionsForClipboard,
} from '../utils/exportReport'

export function ExportCenterPanel({
  analysis,
  blueprint,
  isGeneratingBlueprint,
  onGenerateBlueprint,
  onBackToWorkspace,
}) {
  const [copiedKey, setCopiedKey] = useState(null)

  async function handleCopy(text, key) {
    try {
      await navigator.clipboard.writeText(text)
      setCopiedKey(key)
      setTimeout(() => setCopiedKey((prev) => (prev === key ? null : prev)), 1800)
    } catch {
      // Ignore clipboard failures
    }
  }

  if (!analysis) {
    return (
      <div className="editorial-card empty-subpage-card">
        <Download size={26} className="card-heading-icon" />
        <h2>Nothing Ready to Export</h2>
        <p>Run a brief analysis in the Workspace to generate Markdown, JSON, and Blueprint exports.</p>
        <button type="button" className="btn-next-navy" onClick={onBackToWorkspace}>
          <ArrowLeft size={15} /> Return to Workspace
        </button>
      </div>
    )
  }

  const markdownPreview = buildMarkdownReport(analysis)

  return (
    <section className="subpage-stack" aria-label="Export center">
      <div className="editorial-card">
        <div className="editorial-card-head">
          <div className="card-heading-wrap">
            <Download size={19} strokeWidth={1.8} className="card-heading-icon" />
            <div>
              <h2 className="editorial-card-title">Export Center</h2>
              <p className="card-head-hint">
                Download stakeholder-ready reports for <strong>{analysis.project_name}</strong> (#{analysis.analysis_id})
              </p>
            </div>
          </div>
        </div>

        <div className="export-cards-grid">
          <div className="bp-box">
            <div className="bp-box-top">
              <span className="bp-box-kicker">Markdown Report</span>
              <FileText size={16} className="card-heading-icon" />
            </div>
            <div className="bp-box-title">Structured Analysis (.md)</div>
            <p className="editorial-body-muted">
              Includes readiness summary, Confirmed/Unclear/Missing items, risks, applied clarifications, and questions.
            </p>
            <div className="export-card-actions">
              <button
                type="button"
                className="btn-editorial-coral"
                onClick={() => exportMarkdownReport(analysis)}
              >
                <Download size={14} />
                <span>Download .md</span>
              </button>
              <button
                type="button"
                className="btn-editorial-outline"
                onClick={() => handleCopy(markdownPreview, 'md')}
              >
                {copiedKey === 'md' ? <Check size={14} /> : <Copy size={14} />}
                <span>{copiedKey === 'md' ? 'Copied' : 'Copy'}</span>
              </button>
            </div>
          </div>

          <div className="bp-box">
            <div className="bp-box-top">
              <span className="bp-box-kicker">API Schema Output</span>
              <FileCode size={16} className="card-heading-icon" />
            </div>
            <div className="bp-box-title">Raw Structured JSON (.json)</div>
            <p className="editorial-body-muted">
              Complete FastAPI JSON payload including extracted facts, evidence quotes, and scoring breakdown.
            </p>
            <div className="export-card-actions">
              <button
                type="button"
                className="btn-next-navy"
                onClick={() => exportJsonReport(analysis)}
              >
                <Download size={14} />
                <span>Download .json</span>
              </button>
            </div>
          </div>

          <div className="bp-box">
            <div className="bp-box-top">
              <span className="bp-box-kicker">Technical Blueprint</span>
              <Layers size={16} className="card-heading-icon" />
            </div>
            <div className="bp-box-title">Project Blueprint (.md)</div>
            <p className="editorial-body-muted">
              Architecture layers, separated MVP scope vs. constraints, data entities, API surface, and 6-stage roadmap.
            </p>
            <div className="export-card-actions">
              {blueprint ? (
                <button
                  type="button"
                  className="btn-editorial-outline"
                  onClick={() => exportBlueprintMarkdown(blueprint)}
                >
                  <Download size={14} />
                  <span>Download Blueprint .md</span>
                </button>
              ) : (
                <button
                  type="button"
                  className="btn-editorial-outline"
                  onClick={onGenerateBlueprint}
                  disabled={isGeneratingBlueprint}
                >
                  {isGeneratingBlueprint ? (
                    <Loader2 size={14} className="spin" />
                  ) : (
                    <Layers size={14} />
                  )}
                  <span>{isGeneratingBlueprint ? 'Generating…' : 'Generate Blueprint First'}</span>
                </button>
              )}
            </div>
          </div>

          <div className="bp-box">
            <div className="bp-box-top">
              <span className="bp-box-kicker">Client Outreach</span>
              <Copy size={16} className="card-heading-icon" />
            </div>
            <div className="bp-box-title">Clarification Questions</div>
            <p className="editorial-body-muted">
              Copy all {analysis.clarification_questions.length} prioritized open questions formatted for email or Slack.
            </p>
            <div className="export-card-actions">
              <button
                type="button"
                className="btn-editorial-outline"
                onClick={() => handleCopy(formatQuestionsForClipboard(analysis), 'questions')}
                disabled={analysis.clarification_questions.length === 0}
              >
                {copiedKey === 'questions' ? <Check size={14} /> : <Copy size={14} />}
                <span>
                  {copiedKey === 'questions' ? 'Copied Questions' : 'Copy Questions'}
                </span>
              </button>
            </div>
          </div>
        </div>

        <div className="export-preview-block">
          <h3>Markdown Report Preview</h3>
          <pre className="export-preview-pre">{markdownPreview}</pre>
        </div>
      </div>
    </section>
  )
}
