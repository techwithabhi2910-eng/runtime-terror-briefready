import { useState } from 'react'
import { Bell, CheckCircle2, RefreshCw, WifiOff } from 'lucide-react'
import { API_DISPLAY_TARGET, IS_REMOTE_API } from '../api/client'

export function WorkspaceHeader({
  eyebrow = 'AI-POWERED BRIEF ANALYSIS',
  healthStatus,
  healthData,
  isCheckingHealth,
  onRecheckHealth,
  onOpenSettings,
  showHero = true,
  pageTitle,
  pageSubtitle,
}) {
  const [showStatusPopover, setShowStatusPopover] = useState(false)
  const isOnline = healthStatus === 'online'

  return (
    <header className="workspace-header">
      {/* Subtle torn-paper collage corner matching reference screenshot */}
      <div className="corner-collage" aria-hidden="true">
        <svg viewBox="0 0 240 130" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path
            d="M78 0 L240 0 L240 88 L206 76 L176 82 L144 62 L114 66 L94 42 L68 24 Z"
            fill="#1D2C36"
            fillOpacity="0.92"
          />
          <path
            d="M126 70 L170 60 L205 68 L240 52 L240 96 L212 104 L182 88 L146 88 Z"
            fill="#F15D49"
          />
          <path
            d="M24 0 L108 0 L98 22 L70 30 L42 18 L18 14 Z"
            fill="#EAE2D5"
          />
        </svg>
      </div>

      {/* Top Eyebrow Strip */}
      <div className="header-top-strip">
        <div className="eyebrow-row">
          <span className="eyebrow-text">{eyebrow}</span>
          <span className="eyebrow-line" aria-hidden="true" />
        </div>

        <div className="header-utility-icons">
          <div className="status-bell-wrap">
            <button
              type="button"
              className="utility-icon-btn"
              onClick={() => setShowStatusPopover((prev) => !prev)}
              aria-label="Backend connection and engine status"
              title={isOnline ? 'API Connected' : 'API Offline'}
            >
              <Bell size={18} strokeWidth={1.8} />
              <span
                className={`utility-status-dot ${isOnline ? 'dot-online' : 'dot-offline'}`}
              />
            </button>

            {showStatusPopover && (
              <div className="status-popover" role="dialog" aria-label="API Status">
                <div className="status-popover-head">
                  {isOnline ? (
                    <span className="popover-badge-online">
                      <CheckCircle2 size={14} /> API Connected
                    </span>
                  ) : (
                    <span className="popover-badge-offline">
                      <WifiOff size={14} /> API Offline
                    </span>
                  )}
                  <button
                    type="button"
                    className="popover-refresh-btn"
                    onClick={onRecheckHealth}
                    disabled={isCheckingHealth}
                    title="Re-check API Health"
                  >
                    <RefreshCw size={13} className={isCheckingHealth ? 'spin' : ''} />
                    <span>Refresh</span>
                  </button>
                </div>

                {healthData ? (
                  <div className="status-popover-meta">
                    <div>
                      <strong>Engine:</strong> {healthData.active_engine}
                    </div>
                    <div>
                      <strong>Mode:</strong> Zero-cost Rule-Based MVP (No LLM API)
                    </div>
                    <div>
                      <strong>Uploads:</strong> {healthData.supported_upload_formats.join(', ')}
                    </div>
                  </div>
                ) : (
                  <p className="status-popover-offline-msg">
                    {IS_REMOTE_API ? (
                      <>
                        Unable to reach <code>{API_DISPLAY_TARGET}</code>. Click Refresh to retry.
                      </>
                    ) : (
                      <>
                        Start FastAPI on <code>127.0.0.1:8000</code> and click Refresh.
                      </>
                    )}
                  </p>
                )}

                <button
                  type="button"
                  className="popover-settings-link"
                  onClick={() => {
                    setShowStatusPopover(false)
                    onOpenSettings()
                  }}
                >
                  Open Settings &amp; Diagnostics →
                </button>
              </div>
            )}
          </div>

          <button
            type="button"
            className="avatar-badge"
            onClick={onOpenSettings}
            title="Runtime Terror — Abhinav Mohan & Abhishek Singh"
            aria-label="Team Runtime Terror Profile and Settings"
          >
            A
          </button>
        </div>
      </div>

      {/* Editorial Hero or Sub-Page Title */}
      {showHero ? (
        <div className="hero-split">
          <div className="hero-left">
            <h1 className="hero-headline">
              Turn Vague Ideas
              <br />
              into{' '}
              <span className="hero-coral-phrase">
                <em>Executable Plans.</em>
                <svg
                  className="hero-underline-svg"
                  viewBox="0 0 290 16"
                  fill="none"
                  preserveAspectRatio="none"
                  aria-hidden="true"
                >
                  <path
                    d="M3 11.5C68 5.2 182 3.1 287 7.8"
                    stroke="#F15D49"
                    strokeWidth="2.8"
                    strokeLinecap="round"
                  />
                </svg>
              </span>
            </h1>
          </div>

          <div className="hero-divider" aria-hidden="true" />

          <div className="hero-right">
            <p className="hero-subcopy">
              Analyze client briefs, uncover gaps, assess risks and get a production-ready project blueprint{' '}
              <span className="subcopy-underline">
                in minutes.
                <svg
                  className="subcopy-underline-svg"
                  viewBox="0 0 100 10"
                  fill="none"
                  preserveAspectRatio="none"
                  aria-hidden="true"
                >
                  <path
                    d="M2 7C28 3.5 66 2.8 98 5.5"
                    stroke="#F15D49"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                </svg>
              </span>
            </p>
          </div>
        </div>
      ) : (
        <div className="subpage-hero">
          <h1 className="subpage-title">{pageTitle}</h1>
          {pageSubtitle && <p className="subpage-subtitle">{pageSubtitle}</p>}
        </div>
      )}
    </header>
  )
}
