import { useState } from 'react'
import { AlertCircle, CheckCircle2, ChevronDown, ChevronUp, HelpCircle } from 'lucide-react'

const COLLAPSED_LIMIT = 5

export function RequirementColumns({ analysis }) {
  const [expandedCards, setExpandedCards] = useState({
    confirmed: false,
    unclear: false,
    missing: false,
  })
  const [selectedItemId, setSelectedItemId] = useState(null)

  function toggleExpand(key) {
    setExpandedCards((prev) => ({ ...prev, [key]: !prev[key] }))
  }

  function toggleItem(id) {
    setSelectedItemId((prev) => (prev === id ? null : id))
  }

  const confirmed = analysis?.confirmed_requirements || []
  const unclear = analysis?.unclear_requirements || []
  const missing = analysis?.missing_requirements || []

  const visibleConfirmed = expandedCards.confirmed
    ? confirmed
    : confirmed.slice(0, COLLAPSED_LIMIT)
  const visibleUnclear = expandedCards.unclear
    ? unclear
    : unclear.slice(0, COLLAPSED_LIMIT)
  const visibleMissing = expandedCards.missing
    ? missing
    : missing.slice(0, COLLAPSED_LIMIT)

  return (
    <section className="req-cards-grid" aria-label="Classified requirements">
      {/* 1. Confirmed Requirements */}
      <article className="req-editorial-card req-card-confirmed">
        <div className="req-card-header">
          <div className="req-card-title-row">
            <CheckCircle2 size={18} strokeWidth={2} className="req-icon-confirmed" />
            <h3>Confirmed Requirements</h3>
          </div>
          <span className="req-count-pill pill-confirmed">{confirmed.length}</span>
        </div>

        {!analysis ? (
          <p className="req-empty-text">
            Explicitly stated client requirements and constraints will appear here after analysis.
          </p>
        ) : confirmed.length === 0 ? (
          <p className="req-empty-text">No explicit confirmed requirements detected.</p>
        ) : (
          <>
            <ul className="req-item-list">
              {visibleConfirmed.map((item) => {
                const isOpen = selectedItemId === item.id
                return (
                  <li key={item.id} className="req-list-entry">
                    <button
                      type="button"
                      className="req-entry-trigger"
                      onClick={() => toggleItem(item.id)}
                      aria-expanded={isOpen}
                    >
                      <CheckCircle2
                        size={15}
                        strokeWidth={2.2}
                        className="req-bullet-icon req-icon-confirmed"
                      />
                      <span className="req-entry-text">{item.title}</span>
                    </button>

                    {isOpen && (
                      <div className="req-entry-detail">
                        <div className="req-detail-meta">
                          <code>{item.id}</code> · {item.category} · {item.confidence} confidence
                          {item.requirement_kind === 'constraint' ? ' · Constraint' : ''}
                        </div>
                        <blockquote className="req-detail-quote">“{item.evidence}”</blockquote>
                        <p>{item.rationale}</p>
                      </div>
                    )}
                  </li>
                )
              })}
            </ul>

            {confirmed.length > COLLAPSED_LIMIT && (
              <button
                type="button"
                className="req-more-btn"
                onClick={() => toggleExpand('confirmed')}
              >
                {expandedCards.confirmed ? (
                  <>
                    <ChevronUp size={14} /> Show less
                  </>
                ) : (
                  <>+{confirmed.length - COLLAPSED_LIMIT} more</>
                )}
              </button>
            )}
          </>
        )}
      </article>

      {/* 2. Unclear Requirements */}
      <article className="req-editorial-card req-card-unclear">
        <div className="req-card-header">
          <div className="req-card-title-row">
            <HelpCircle size={18} strokeWidth={2} className="req-icon-unclear" />
            <h3>Unclear Requirements</h3>
          </div>
          <span className="req-count-pill pill-unclear">{unclear.length}</span>
        </div>

        {!analysis ? (
          <p className="req-empty-text">
            Vague qualifiers, hedging phrases, and underspecified features will be flagged here.
          </p>
        ) : unclear.length === 0 ? (
          <p className="req-empty-text">No ambiguity flags detected.</p>
        ) : (
          <>
            <ul className="req-item-list">
              {visibleUnclear.map((item) => {
                const isOpen = selectedItemId === item.id
                return (
                  <li key={item.id} className="req-list-entry">
                    <button
                      type="button"
                      className="req-entry-trigger"
                      onClick={() => toggleItem(item.id)}
                      aria-expanded={isOpen}
                    >
                      <HelpCircle
                        size={15}
                        strokeWidth={2.2}
                        className="req-bullet-icon req-icon-unclear"
                      />
                      <span className="req-entry-text">{item.title}</span>
                    </button>

                    {isOpen && (
                      <div className="req-entry-detail">
                        <div className="req-detail-meta">
                          <code>{item.id}</code> · {item.category} · {item.impact} impact
                        </div>
                        <blockquote className="req-detail-quote">“{item.evidence}”</blockquote>
                        <p>{item.ambiguity_reason}</p>
                        <div className="req-detail-question">
                          <strong>Ask client:</strong> {item.clarification_question}
                        </div>
                      </div>
                    )}
                  </li>
                )
              })}
            </ul>

            {unclear.length > COLLAPSED_LIMIT && (
              <button
                type="button"
                className="req-more-btn"
                onClick={() => toggleExpand('unclear')}
              >
                {expandedCards.unclear ? (
                  <>
                    <ChevronUp size={14} /> Show less
                  </>
                ) : (
                  <>
                    <ChevronDown size={14} /> +{unclear.length - COLLAPSED_LIMIT} more
                  </>
                )}
              </button>
            )}
          </>
        )}
      </article>

      {/* 3. Missing Requirements */}
      <article className="req-editorial-card req-card-missing">
        <div className="req-card-header">
          <div className="req-card-title-row">
            <AlertCircle size={18} strokeWidth={2} className="req-icon-missing" />
            <h3>Missing Requirements</h3>
          </div>
          <span className="req-count-pill pill-missing">{missing.length}</span>
        </div>

        {!analysis ? (
          <p className="req-empty-text">
            Omitted discovery dimensions (auth, data model, timeline, budget, acceptance) appear here.
          </p>
        ) : missing.length === 0 ? (
          <p className="req-empty-text">All core discovery dimensions were covered.</p>
        ) : (
          <>
            <ul className="req-item-list">
              {visibleMissing.map((item) => {
                const isOpen = selectedItemId === item.id
                return (
                  <li key={item.id} className="req-list-entry">
                    <button
                      type="button"
                      className="req-entry-trigger"
                      onClick={() => toggleItem(item.id)}
                      aria-expanded={isOpen}
                    >
                      <AlertCircle
                        size={15}
                        strokeWidth={2.2}
                        className="req-bullet-icon req-icon-missing"
                      />
                      <span className="req-entry-text">{item.title}</span>
                    </button>

                    {isOpen && (
                      <div className="req-entry-detail">
                        <div className="req-detail-meta">
                          <code>{item.id}</code> · {item.category} · {item.priority} priority
                        </div>
                        <p>{item.why_it_matters}</p>
                        <div className="req-detail-question">
                          <strong>Ask client:</strong> {item.clarification_question}
                        </div>
                      </div>
                    )}
                  </li>
                )
              })}
            </ul>

            {missing.length > COLLAPSED_LIMIT && (
              <button
                type="button"
                className="req-more-btn"
                onClick={() => toggleExpand('missing')}
              >
                {expandedCards.missing ? (
                  <>
                    <ChevronUp size={14} /> Show less
                  </>
                ) : (
                  <>
                    <ChevronDown size={14} /> +{missing.length - COLLAPSED_LIMIT} more
                  </>
                )}
              </button>
            )}
          </>
        )}
      </article>
    </section>
  )
}
