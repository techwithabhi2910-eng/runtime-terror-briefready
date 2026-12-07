import { useState } from 'react'
import {
  AlertCircle,
  ArrowLeft,
  Check,
  Copy,
  Database,
  Download,
  GitBranch,
  Layers,
  Loader2,
  Server,
  Sparkles,
} from 'lucide-react'
import { exportBlueprintMarkdown } from '../utils/exportReport'

export function BlueprintPanel({
  analysis,
  blueprint,
  isGenerating,
  errorMessage,
  onGenerateBlueprint,
  onBackToWorkspace,
}) {
  const [copied, setCopied] = useState(false)
  const analysisId = analysis?.analysis_id
  const isStale = blueprint && analysisId && blueprint.based_on_analysis_id !== analysisId

  async function handleCopyMarkdown() {
    if (!blueprint?.blueprint_markdown) return
    try {
      await navigator.clipboard.writeText(blueprint.blueprint_markdown)
      setCopied(true)
      setTimeout(() => setCopied(false), 1800)
    } catch {
      // Ignore clipboard failures
    }
  }

  return (
    <section className="subpage-stack" aria-label="Automated project blueprint">
      <div className="subpage-toolbar">
        <button type="button" className="btn-editorial-outline" onClick={onBackToWorkspace}>
          <ArrowLeft size={15} />
          <span>Back to Workspace</span>
        </button>

        {analysis && (
          <div className="subpage-status-pills">
            <span className="editorial-meta-pill">#{analysis.analysis_id}</span>
            <span className="editorial-meta-pill">{analysis.project_name}</span>
          </div>
        )}
      </div>

      <div className="editorial-card">
        <div className="editorial-card-head blueprint-head-wrap">
          <div className="card-heading-wrap">
            <Layers size={19} strokeWidth={1.8} className="card-heading-icon" />
            <div>
              <h2 className="editorial-card-title">Automated Project Blueprint</h2>
              <p className="card-head-hint">
                Synthesized strictly from analyzed requirements with missing decisions labeled as explicit assumptions
              </p>
            </div>
          </div>

          <div className="blueprint-toolbar-btns">
            {analysis && (
              <button
                type="button"
                className="btn-editorial-coral"
                onClick={onGenerateBlueprint}
                disabled={isGenerating}
              >
                {isGenerating ? (
                  <>
                    <Loader2 size={14} className="spin" />
                    <span>Generating…</span>
                  </>
                ) : (
                  <>
                    <Sparkles size={14} />
                    <span>{blueprint ? 'Regenerate Blueprint' : 'Generate Blueprint'}</span>
                  </>
                )}
              </button>
            )}

            {blueprint && (
              <>
                <button
                  type="button"
                  className="btn-editorial-outline"
                  onClick={() => exportBlueprintMarkdown(blueprint)}
                >
                  <Download size={14} />
                  <span>Blueprint .md</span>
                </button>
                <button
                  type="button"
                  className="btn-editorial-outline"
                  onClick={handleCopyMarkdown}
                >
                  {copied ? <Check size={14} /> : <Copy size={14} />}
                  <span>{copied ? 'Copied' : 'Copy'}</span>
                </button>
              </>
            )}
          </div>
        </div>

        {errorMessage && (
          <div className="editorial-alert alert-coral" role="alert">
            <AlertCircle size={16} />
            <span>{errorMessage}</span>
          </div>
        )}

        {isStale && (
          <div className="editorial-alert alert-amber" role="status">
            <AlertCircle size={16} />
            <span>
              Requirements changed since this blueprint was created. Click <strong>Regenerate Blueprint</strong> to update.
            </span>
          </div>
        )}

        {!analysis && !blueprint && (
          <div className="editorial-empty-box">
            Analyze a client brief in the Workspace first, then generate a structured engineering blueprint here.
          </div>
        )}

        {analysis && !blueprint && !isGenerating && (
          <div className="editorial-empty-box">
            Click <strong>Generate Blueprint</strong> above to synthesize architecture layers, separated MVP functional scope vs. constraints, domain entities, API endpoints, a 6-stage roadmap, and explicit assumptions.
          </div>
        )}

        {blueprint && (
          <div className="blueprint-content-stack">
            <div className="blueprint-exec-banner">
              <div className="subpage-status-pills">
                <span className="editorial-meta-pill">{blueprint.blueprint_id}</span>
                <span className="editorial-meta-pill">Source: #{blueprint.based_on_analysis_id}</span>
                <span className="editorial-meta-pill">
                  Readiness: {blueprint.readiness_score}% ({blueprint.readiness_status})
                </span>
              </div>
              <p className="blueprint-exec-copy">{blueprint.executive_summary}</p>
              {blueprint.extracted_facts && (
                <div className="facts-pill-row">
                  {blueprint.extracted_facts.budgets?.length > 0 && (
                    <span className="editorial-status-chip chip-confirmed">
                      Budget: {blueprint.extracted_facts.budgets.join(', ')}
                    </span>
                  )}
                  {blueprint.extracted_facts.deadlines?.length > 0 && (
                    <span className="editorial-status-chip chip-confirmed">
                      Deadline: {blueprint.extracted_facts.deadlines.join(', ')}
                    </span>
                  )}
                  {blueprint.extracted_facts.platforms?.length > 0 && (
                    <span className="editorial-cat-chip">
                      Platforms: {blueprint.extracted_facts.platforms.join(', ')}
                    </span>
                  )}
                  {blueprint.extracted_facts.payment_providers?.length > 0 && (
                    <span className="editorial-cat-chip">
                      Payments: {blueprint.extracted_facts.payment_providers.join(', ')}
                    </span>
                  )}
                  {blueprint.extracted_facts.user_volumes?.length > 0 && (
                    <span className="editorial-cat-chip">
                      Scale: {blueprint.extracted_facts.user_volumes.join(', ')}
                    </span>
                  )}
                </div>
              )}
            </div>

            {/* Architecture Layers */}
            <div className="bp-block">
              <h3 className="bp-section-heading">
                <Layers size={16} /> Recommended Architecture
              </h3>
              <div className="bp-arch-grid">
                {blueprint.architecture.map((layer) => (
                  <div key={layer.layer} className="bp-box">
                    <div className="bp-box-top">
                      <span className="bp-box-kicker">{layer.layer}</span>
                      <span
                        className={`editorial-status-chip ${
                          layer.source_status === 'confirmed_by_client'
                            ? 'chip-confirmed'
                            : 'chip-unclear'
                        }`}
                      >
                        {layer.source_status === 'confirmed_by_client'
                          ? 'Client Confirmed'
                          : 'Assumption'}
                      </span>
                    </div>
                    <div className="bp-box-title">{layer.recommendation}</div>
                    <p className="editorial-body-muted">{layer.rationale}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Functional Features vs Delivery Constraints */}
            <div className="bp-two-col">
              <div className="bp-box">
                <h3 className="bp-section-heading">
                  MVP Functional Features ({blueprint.in_scope_features.length})
                </h3>
                {blueprint.in_scope_features.length === 0 ? (
                  <p className="editorial-body-muted">No confirmed functional MVP features yet.</p>
                ) : (
                  <ul className="bp-bullets">
                    {blueprint.in_scope_features.map((feat) => (
                      <li key={feat.source_id}>
                        <code className="editorial-code-id">{feat.source_id}</code>{' '}
                        <strong>[{feat.category}]</strong> {feat.original_text || feat.title}
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="bp-box">
                <h3 className="bp-section-heading">
                  Delivery &amp; Resource Constraints ({(blueprint.delivery_constraints || []).length})
                </h3>
                {!blueprint.delivery_constraints || blueprint.delivery_constraints.length === 0 ? (
                  <p className="editorial-body-muted">
                    No explicit timeline, budget, or hosting constraints confirmed.
                  </p>
                ) : (
                  <ul className="bp-bullets">
                    {blueprint.delivery_constraints.map((con) => (
                      <li key={`${con.source_id}-${con.constraint_type}`}>
                        <code className="editorial-code-id">{con.source_id}</code>{' '}
                        <strong>[{con.category}]</strong> {con.text}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>

            {blueprint.pending_clarification_items.length > 0 && (
              <div className="bp-box">
                <h3 className="bp-section-heading">
                  Pending Clarification ({blueprint.pending_clarification_items.length})
                </h3>
                <ul className="bp-bullets">
                  {blueprint.pending_clarification_items.map((item) => (
                    <li key={item.source_id}>
                      <code className="editorial-code-id">{item.source_id}</code>{' '}
                      <strong>[{item.category}]</strong> {item.title}
                      {item.original_text && (
                        <span className="question-source-note"> ({item.original_text})</span>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Entities & APIs */}
            <div className="bp-two-col">
              <div className="bp-box">
                <h3 className="bp-section-heading">
                  <Database size={15} /> Suggested Data Entities (Not Client-Confirmed)
                </h3>
                <ul className="bp-bullets">
                  {blueprint.data_entities.map((ent) => (
                    <li key={ent.name}>
                      <strong>{ent.name}</strong>{' '}
                      <span className="editorial-status-chip chip-unclear">
                        {ent.source_status === 'suggested_from_brief'
                          ? 'Suggested (Inferred)'
                          : 'Assumption'}
                      </span>
                      <div className="editorial-body-muted">{ent.purpose}</div>
                      <code>{ent.key_fields.join(', ')}</code>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="bp-box">
                <h3 className="bp-section-heading">
                  <Server size={15} /> API Endpoints
                </h3>
                <ul className="bp-bullets">
                  {blueprint.suggested_endpoints.map((ep, idx) => (
                    <li key={`${ep.method}-${ep.path}-${idx}`}>
                      <code>
                        {ep.method} {ep.path}
                      </code>{' '}
                      <span
                        className={`editorial-status-chip ${
                          ep.source_status === 'confirmed_from_requirements'
                            ? 'chip-confirmed'
                            : 'chip-neutral'
                        }`}
                      >
                        {ep.source_status === 'confirmed_from_requirements'
                          ? 'Confirmed'
                          : ep.source_status === 'suggested_extension'
                            ? 'Suggested'
                            : 'Assumption'}
                      </span>
                      <div className="editorial-body-muted">
                        {ep.summary}
                        {ep.linked_requirement_ids?.length > 0 && (
                          <span> · Linked: {ep.linked_requirement_ids.join(', ')}</span>
                        )}
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            {/* 6-Stage Roadmap */}
            <div className="bp-block">
              <h3 className="bp-section-heading">
                <GitBranch size={16} /> 6-Stage Delivery Roadmap
              </h3>
              <div className="bp-roadmap-grid">
                {blueprint.delivery_roadmap.map((phase) => (
                  <div key={phase.phase} className="bp-box">
                    <div className="bp-box-top">
                      <span className="bp-box-kicker">{phase.stage || 'Stage'}</span>
                      {phase.linked_requirement_ids?.length > 0 && (
                        <span className="editorial-cat-chip">
                          {phase.linked_requirement_ids.join(', ')}
                        </span>
                      )}
                    </div>
                    <div className="bp-box-title">{phase.phase}</div>
                    <p className="editorial-body-muted">{phase.focus}</p>
                    <ul className="bp-bullets">
                      {phase.deliverables.map((d, idx) => (
                        <li key={idx}>{d}</li>
                      ))}
                    </ul>
                    {phase.dependencies?.length > 0 && (
                      <div className="question-source-note">
                        <strong>Depends on:</strong> {phase.dependencies.join('; ')}
                      </div>
                    )}
                    {phase.unresolved_decisions?.length > 0 && (
                      <div className="req-detail-question">
                        <strong>Unresolved decisions:</strong>{' '}
                        {phase.unresolved_decisions.join(' | ')}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {/* Explicit Assumptions */}
            <div className="bp-assumptions-panel">
              <h3>Explicit Assumptions ({blueprint.explicit_assumptions.length})</h3>
              {blueprint.explicit_assumptions.length === 0 ? (
                <p className="editorial-body-muted">
                  All major architectural and delivery choices were confirmed by the stakeholder.
                </p>
              ) : (
                <ul className="bp-bullets">
                  {blueprint.explicit_assumptions.map((asm) => (
                    <li key={asm.id}>
                      <code className="editorial-code-id">{asm.id}</code>{' '}
                      <strong>[{asm.category}]</strong> {asm.assumption}{' '}
                      <span className="question-source-note">— Reason: {asm.reason}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )}
      </div>
    </section>
  )
}
