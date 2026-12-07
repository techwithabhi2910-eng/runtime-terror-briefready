import {
  Clock,
  Download,
  Home,
  Layers,
  Menu,
  Settings,
  X,
} from 'lucide-react'

const NAV_ITEMS = [
  { id: 'workspace', label: 'Workspace', icon: Home },
  { id: 'blueprints', label: 'Blueprints', icon: Layers },
  { id: 'history', label: 'History', icon: Clock },
  { id: 'exports', label: 'Export Center', icon: Download },
  { id: 'settings', label: 'Settings', icon: Settings },
]

export function Sidebar({
  activePage,
  onNavigate,
  mobileOpen,
  onToggleMobile,
  historyCount,
  hasBlueprint,
}) {
  const isWorkspaceFamily =
    activePage === 'workspace' ||
    activePage === 'clarifications' ||
    activePage === 'risks'

  return (
    <>
      {/* Mobile Top Header */}
      <div className="mobile-topbar">
        <button
          type="button"
          className="mobile-menu-btn"
          onClick={onToggleMobile}
          aria-label={mobileOpen ? 'Close navigation' : 'Open navigation'}
          aria-expanded={mobileOpen}
        >
          {mobileOpen ? <X size={20} /> : <Menu size={20} />}
        </button>

        <div className="mobile-brand">
          <span className="sidebar-logo-brief">Brief</span>
          <span className="sidebar-logo-ready">Ready</span>
        </div>

        <span className="mobile-page-tag">
          {activePage === 'clarifications'
            ? 'Clarify'
            : activePage === 'risks'
              ? 'Risks'
              : NAV_ITEMS.find((n) => n.id === activePage)?.label || 'Workspace'}
        </span>
      </div>

      {mobileOpen && (
        <div
          className="sidebar-backdrop"
          onClick={onToggleMobile}
          aria-hidden="true"
        />
      )}

      <aside
        className={`editorial-sidebar ${mobileOpen ? 'open' : ''}`}
        aria-label="Primary navigation"
      >
        <div className="sidebar-top">
          <div className="sidebar-brand">
            <div className="sidebar-logo">
              <span className="sidebar-logo-brief">Brief</span>
              <span className="sidebar-logo-ready">Ready</span>
            </div>
            <div className="sidebar-subtitle">
              CLIENT BRIEF
              <br />
              INTELLIGENCE PLATFORM
            </div>
          </div>

          <nav className="sidebar-nav">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon
              const isActive =
                item.id === 'workspace'
                  ? isWorkspaceFamily
                  : activePage === item.id

              return (
                <button
                  key={item.id}
                  type="button"
                  className={`sidebar-nav-item ${isActive ? 'active' : ''}`}
                  onClick={() => onNavigate(item.id)}
                  aria-current={isActive ? 'page' : undefined}
                >
                  <Icon size={17} strokeWidth={1.9} />
                  <span>{item.label}</span>
                  {item.id === 'history' && historyCount > 0 && (
                    <span className="nav-mini-badge">{historyCount}</span>
                  )}
                  {item.id === 'blueprints' && hasBlueprint && (
                    <span className="nav-mini-dot" aria-label="Blueprint ready" />
                  )}
                </button>
              )
            })}
          </nav>
        </div>

        {/* Hand-drawn document sketch & torn coral paper decoration matching reference */}
        <div className="sidebar-art" aria-hidden="true">
          <svg
            className="sidebar-sketch-svg"
            viewBox="0 0 180 140"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <g transform="rotate(-11 85 75)">
              <rect
                x="34"
                y="18"
                width="104"
                height="112"
                rx="4"
                stroke="#435664"
                strokeWidth="1.5"
                fill="#162733"
                fillOpacity="0.55"
              />
              <rect x="48" y="34" width="12" height="12" rx="1.5" stroke="#536877" strokeWidth="1.3" />
              <line x1="68" y1="40" x2="122" y2="40" stroke="#485B69" strokeWidth="1.5" strokeLinecap="round" />
              <rect x="48" y="56" width="12" height="12" rx="1.5" stroke="#536877" strokeWidth="1.3" />
              <line x1="68" y1="62" x2="118" y2="62" stroke="#485B69" strokeWidth="1.5" strokeLinecap="round" />
              <rect x="48" y="78" width="12" height="12" rx="1.5" stroke="#536877" strokeWidth="1.3" />
              <line x1="68" y1="84" x2="108" y2="84" stroke="#485B69" strokeWidth="1.5" strokeLinecap="round" />
              <line x1="48" y1="104" x2="94" y2="104" stroke="#485B69" strokeWidth="1.5" strokeLinecap="round" />
              <circle cx="112" cy="84" r="19" stroke="#F15D49" strokeWidth="2.2" />
              <path
                d="M104 84.5L110 90.5L121 78"
                stroke="#F15D49"
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </g>
          </svg>

          <svg
            className="sidebar-torn-coral"
            viewBox="0 0 228 62"
            preserveAspectRatio="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <path
              d="M0 10 L18 14 L34 9 L55 18 L76 15 L96 24 L118 22 L139 32 L158 31 L180 42 L202 44 L228 54 L228 62 L0 62 Z"
              fill="#F15D49"
            />
          </svg>
        </div>
      </aside>
    </>
  )
}
