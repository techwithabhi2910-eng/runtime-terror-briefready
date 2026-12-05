import {
  CheckCircle2,
  Cpu,
  Download,
  FileCode,
  FileText,
  RefreshCw,
  Wifi,
  WifiOff,
} from 'lucide-react'

export function HeaderBar({
  healthStatus,
  healthData,
  isCheckingHealth,
  onRecheckHealth,
  analysis,
  onExportMarkdown,
  onExportJson,
}) {
  const isOnline = healthStatus === 'online'
  const isChecking = healthStatus === 'checking' || isCheckingHealth

  return (
    <header className="topbar">
      <div className="topbar-inner">
        <div className="brand">
          <div className="brand-mark" aria-hidden="true">
            <FileText size={20} strokeWidth={2.2} />
          </div>
          <div className="brand-copy">
            <div className="brand-title-row">
              <span className="brand-name">BriefReady</span>
              <span className="brand-badge">Runtime Terror</span>
            </div>
            <p className="brand-subtitle">
              Unstructured client requests to actionable engineering specs
            </p>
          </div>
        </div>

        <div className="topbar-actions">
          <div
            className={`status-pill ${
              isOnline ? 'status-online' : isChecking ? 'status-checking' : 'status-offline'
            }`}
            title={
              isOnline && healthData
                ? `${healthData.service} v${healthData.version} (${healthData.active_engine})`
                : 'Backend connection status'
            }
          >
            {isOnline ? (
              <Wifi size={14} />
            ) : isChecking ? (
              <RefreshCw size={14} className="spin" />
            ) : (
              <WifiOff size={14} />
            )}
            <span>
              {isOnline
                ? 'API Connected'
                : isChecking
                  ? 'Checking API…'
                  : 'API Offline'}
            </span>
            <button
              type="button"
              className="status-refresh-btn"
              onClick={onRecheckHealth}
              disabled={isChecking}
              title="Re-check FastAPI backend health"
              aria-label="Re-check FastAPI backend health"
            >
              <RefreshCw size={12} className={isChecking ? 'spin' : ''} />
            </button>
          </div>

          <div className="engine-pill" title="Active requirement analysis engine">
            <Cpu size={14} />
            <span>
              {healthData?.active_engine
                ? 'Rule-Based MVP'
                : 'Rule-Based Engine'}
            </span>
          </div>

          {analysis && (
            <div className="export-group">
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={onExportMarkdown}
                title="Download structured Markdown report"
              >
                <Download size={14} />
                <span>Export .md</span>
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={onExportJson}
                title="Download raw JSON analysis"
              >
                <FileCode size={14} />
                <span>JSON</span>
              </button>
            </div>
          )}
        </div>
      </div>

      {isOnline && healthData && (
        <div className="engine-disclosure-bar">
          <div className="engine-disclosure-inner">
            <CheckCircle2 size={14} className="disclosure-icon" />
            <span>
              Active Engine: <strong>{healthData.active_engine}</strong> · Free deterministic NLP/rule analysis (No paid LLM calls) · Supported uploads:{' '}
              <code>{healthData.supported_upload_formats.join(', ')}</code>
            </span>
          </div>
        </div>
      )}
    </header>
  )
}
