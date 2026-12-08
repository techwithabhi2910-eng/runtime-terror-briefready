import { CheckCircle2, Cpu, RefreshCw, Settings, WifiOff } from 'lucide-react'
import { API_DISPLAY_TARGET, IS_REMOTE_API } from '../api/client'

export function SettingsPanel({
  healthStatus,
  healthData,
  isCheckingHealth,
  onRecheckHealth,
  historyCount,
  onClearHistory,
}) {
  const isOnline = healthStatus === 'online'

  return (
    <section className="subpage-stack" aria-label="Settings and diagnostics">
      <div className="editorial-card">
        <div className="editorial-card-head">
          <div className="card-heading-wrap">
            <Settings size={19} strokeWidth={1.8} className="card-heading-icon" />
            <div>
              <h2 className="editorial-card-title">Settings &amp; System Diagnostics</h2>
              <p className="card-head-hint">
                FastAPI backend connectivity, analysis engine disclosure, and local session state
              </p>
            </div>
          </div>

          <button
            type="button"
            className="btn-editorial-outline"
            onClick={onRecheckHealth}
            disabled={isCheckingHealth}
          >
            <RefreshCw size={14} className={isCheckingHealth ? 'spin' : ''} />
            <span>Re-check API Health</span>
          </button>
        </div>

        <div className="bp-two-col">
          <div className="bp-box">
            <div className="bp-box-top">
              <span className="bp-box-kicker">Backend Connection</span>
              <span
                className={`editorial-status-chip ${isOnline ? 'chip-confirmed' : 'chip-missing'}`}
              >
                {isOnline ? (
                  <>
                    <CheckCircle2 size={12} /> Connected
                  </>
                ) : (
                  <>
                    <WifiOff size={12} /> Offline
                  </>
                )}
              </span>
            </div>
            {healthData ? (
              <ul className="bp-bullets">
                <li>
                  <strong>Service:</strong> {healthData.service} v{healthData.version}
                </li>
                <li>
                  <strong>Team:</strong> {healthData.team}
                </li>
                <li>
                  <strong>Supported Upload Formats:</strong>{' '}
                  <code>{healthData.supported_upload_formats.join(', ')}</code>
                </li>
                <li>
                  <strong>Last Health Check:</strong>{' '}
                  {new Date(healthData.timestamp).toLocaleString()}
                </li>
              </ul>
            ) : (
              <p className="editorial-body-muted">
                {IS_REMOTE_API ? (
                  <>
                    Cannot reach FastAPI at <code>{API_DISPLAY_TARGET}</code>. Verify the Render
                    service is awake and allows CORS from this origin, then click Re-check API Health.
                  </>
                ) : (
                  <>
                    Cannot reach FastAPI at <code>http://127.0.0.1:8000</code>. Start Uvicorn from{' '}
                    <code>backend/</code> and click Re-check API Health.
                  </>
                )}
              </p>
            )}
          </div>

          <div className="bp-box">
            <div className="bp-box-top">
              <span className="bp-box-kicker">Analysis Engine</span>
              <Cpu size={15} className="card-heading-icon" />
            </div>
            <div className="bp-box-title">
              {healthData?.active_engine || 'Rule-Based Heuristic Engine v1'}
            </div>
            <ul className="bp-bullets">
              <li>
                <strong>Active Mode:</strong> Free deterministic rule-based NLP &amp; heuristic engine (zero paid APIs).
              </li>
              <li>
                <strong>LLM Interface:</strong> Modular <code>BaseRequirementAnalyzer</code> ready for optional future Gemini integration (<code>GeminiRequirementAnalyzer</code>).
              </li>
              <li>
                <strong>Saved Browser History:</strong> {historyCount} session(s) stored locally.
              </li>
            </ul>
            {historyCount > 0 && (
              <div style={{ marginTop: 8 }}>
                <button type="button" className="btn-editorial-outline" onClick={onClearHistory}>
                  Clear Saved History
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  )
}
