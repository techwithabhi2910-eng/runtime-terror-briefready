import { useState } from 'react'
import {
  AlertCircle,
  Check,
  Copy,
  Database,
  Download,
  GitBranch,
  Layers,
  Loader2,
  Rocket,
  Server,
  Sparkles,
} from 'lucide-react'
import { exportBlueprintMarkdown } from '../utils/exportReport'

export function BlueprintPanel({
  analysisId,
  blueprint,
  isGenerating,
  errorMessage,
  onGenerateBlueprint,
}) {
  const [copied, setCopied] = useState(false)
  const isStale = blueprint && blueprint.based_on_analysis_id !== analysisId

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
    <div className="card blueprint-card">
      <div className="blueprint-header">
        <div className="section-title-group blueprint-title-accent">
          <Rocket size={20} />
          <div>
            <h3>Automated Project Blueprint Generator</h3>
            <p>
              Synthesized strictly from analyzed requirements, with missing decisions marked as explicit assumptions
            </p>
          </div>
        </div>

        <div className="blueprint-actions">
          <button
            type="button"
            className="btn btn-primary btn-sm"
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
                <span>
                  {blueprint ? 'Regenerate Blueprint' : 'Generate Project Blueprint'}
                </span>
              </>
            )}
          </button>

          {blueprint && (
            <>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => exportBlueprintMarkdown(blueprint)}
              >
                <Download size={14} />
                <span>Blueprint .md</span>
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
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
        <div className="alert-banner alert-error" role="alert">
          <AlertCircle size={16} />
          <div className="alert-content">{errorMessage}</div>
        </div>
      )}

      {isStale && (
        <div className="alert-banner alert-warning" role="status">
          <AlertCircle size={16} />
          <div className="alert-content">
            Requirements were updated after this blueprint was generated. Click <strong>Regenerate Blueprint</strong> to refresh.
          </div>
        </div>
      )}

      {!blueprint && !isGenerating && (
        <div className="blueprint-empty">
          <p>
            Click <strong>Generate Project Blueprint</strong> to synthesize recommended architecture layers, MVP scope vs. pending items, inferred data entities, REST API endpoints, delivery phases, and explicit assumptions from this analysis.
          </p>
        </div>
      )}

      {blueprint && (
        <div className="blueprint-body">
          <div className="blueprint-summary-box">
            <div className="summary-meta-pills">
              <span className="meta-pill">{blueprint.blueprint_id}</span>
              <span className="meta-pill">Source: {blueprint.based_on_analysis_id}</span>
              <span className="meta-pill">
                Readiness: {blueprint.readiness_score}/100 ({blueprint.readiness_status})
              </span>
            </div>
            <p className="blueprint-exec">{blueprint.executive_summary}</p>
            {blueprint.extracted_facts && (
              <div className="facts-strip">
                {blueprint.extracted_facts.budgets?.length > 0 && (
                  <span className="tag-chip tag-chip-covered">
                    Budget: {blueprint.extracted_facts.budgets.join(', ')}
                  </span>
                )}
                {blueprint.extracted_facts.deadlines?.length > 0 && (
                  <span className="tag-chip tag-chip-covered">
                    Deadline: {blueprint.extracted_facts.deadlines.join(', ')}
                  </span>
                )}
                {blueprint.extracted_facts.platforms?.length > 0 && (
                  <span className="tag-chip">
                    Platform: {blueprint.extracted_facts.platforms.join(', ')}
                  </span>
                )}
                {blueprint.extracted_facts.payment_providers?.length > 0 && (
                  <span className="tag-chip">
                    Payments: {blueprint.extracted_facts.payment_providers.join(', ')}
                  </span>
                )}
                {blueprint.extracted_facts.user_volumes?.length > 0 && (
                  <span className="tag-chip">
                    Scale: {blueprint.extracted_facts.user_volumes.join(', ')}
                  </span>
                )}
              </div>
            )}
          </div>

          {/* Architecture Layers */}
          <div className="bp-section">
            <h4 className="bp-heading">
              <Layers size={16} /> Recommended Architecture
            </h4>
            <div className="bp-arch-grid">
              {blueprint.architecture.map((layer) => (
                <div key={layer.layer} className="bp-subcard">
                  <div className="bp-subcard-top">
                    <span className="bp-layer-name">{layer.layer}</span>
                    <span
                      className={`badge ${
                        layer.source_status === 'confirmed_by_client'
                          ? 'badge-high'
                          : 'badge-priority-high'
                      }`}
                    >
                      {layer.source_status === 'confirmed_by_client'
                        ? 'Client Confirmed'
                        : 'Assumption'}
                    </span>
                  </div>
                  <div className="bp-layer-rec">{layer.recommendation}</div>
                  <p className="req-rationale">{layer.rationale}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Functional Scope vs Delivery Constraints & Pending */}
          <div className="bp-two-col">
            <div className="bp-subcard">
              <h4 className="bp-heading">
                MVP Functional Features ({blueprint.in_scope_features.length})
              </h4>
              {blueprint.in_scope_features.length === 0 ? (
                <p className="req-rationale">No confirmed functional MVP features yet.</p>
              ) : (
                <ul className="bp-list">
                  {blueprint.in_scope_features.map((feat) => (
                    <li key={feat.source_id}>
                      <span className="req-id">{feat.source_id}</span>{' '}
                      <strong>[{feat.category}]</strong>{' '}
                      {feat.original_text || feat.title}
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="bp-subcard">
              <h4 className="bp-heading">
                Delivery &amp; Resource Constraints ({(blueprint.delivery_constraints || []).length})
              </h4>
              {!blueprint.delivery_constraints || blueprint.delivery_constraints.length === 0 ? (
                <p className="req-rationale">
                  No explicit timeline, budget, or hosting constraints confirmed.
                </p>
              ) : (
                <ul className="bp-list">
                  {blueprint.delivery_constraints.map((con) => (
                    <li key={`${con.source_id}-${con.constraint_type}`}>
                      <span className="req-id">{con.source_id}</span>{' '}
                      <strong>[{con.category}]</strong> {con.text}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          {blueprint.pending_clarification_items.length > 0 && (
            <div className="bp-subcard">
              <h4 className="bp-heading">
                Pending Clarification ({blueprint.pending_clarification_items.length})
              </h4>
              <ul className="bp-list">
                {blueprint.pending_clarification_items.map((item) => (
                  <li key={item.source_id}>
                    <span className="req-id">{item.source_id}</span>{' '}
                    <strong>[{item.category}]</strong> {item.title}
                    {item.original_text && (
                      <span className="source-chip"> ({item.original_text})</span>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Entities & Endpoints */}
          <div className="bp-two-col">
            <div className="bp-subcard">
              <h4 className="bp-heading">
                <Database size={15} /> Suggested Data Entities (Not Client-Confirmed)
              </h4>
              <ul className="bp-list">
                {blueprint.data_entities.map((ent) => (
                  <li key={ent.name}>
                    <strong>{ent.name}</strong>{' '}
                    <span className="badge badge-priority-high">
                      {ent.source_status === 'suggested_from_brief'
                        ? 'Suggested (Inferred)'
                        : 'Assumption'}
                    </span>
                    <div className="req-rationale">{ent.purpose}</div>
                    <code>{ent.key_fields.join(', ')}</code>
                  </li>
                ))}
              </ul>
            </div>

            <div className="bp-subcard">
              <h4 className="bp-heading">
                <Server size={15} /> API Endpoints
              </h4>
              <ul className="bp-list">
                {blueprint.suggested_endpoints.map((ep, idx) => (
                  <li key={`${ep.method}-${ep.path}-${idx}`}>
                    <code>
                      {ep.method} {ep.path}
                    </code>{' '}
                    <span
                      className={`badge ${
                        ep.source_status === 'confirmed_from_requirements'
                          ? 'badge-high'
                          : 'badge-medium'
                      }`}
                    >
                      {ep.source_status === 'confirmed_from_requirements'
                        ? 'Confirmed'
                        : ep.source_status === 'suggested_extension'
                          ? 'Suggested'
                          : 'Assumption'}
                    </span>{' '}
                    <div>
                      {ep.summary}
                      {ep.linked_requirement_ids?.length > 0 && (
                        <span className="source-chip">
                          {' '}
                          · Linked: {ep.linked_requirement_ids.join(', ')}
                        </span>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* 6-Stage Roadmap */}
          <div className="bp-section">
            <h4 className="bp-heading">
              <GitBranch size={16} /> 6-Stage Delivery Roadmap
            </h4>
            <div className="bp-roadmap-grid">
              {blueprint.delivery_roadmap.map((phase) => (
                <div key={phase.phase} className="bp-subcard">
                  <div className="bp-subcard-top">
                    <span className="bp-layer-name">{phase.stage || 'Stage'}</span>
                    {phase.linked_requirement_ids?.length > 0 && (
                      <span className="req-category">
                        {phase.linked_requirement_ids.join(', ')}
                      </span>
                    )}
                  </div>
                  <div className="bp-layer-rec">{phase.phase}</div>
                  <p className="req-rationale">{phase.focus}</p>
                  <ul className="bp-list">
                    {phase.deliverables.map((d, idx) => (
                      <li key={idx}>{d}</li>
                    ))}
                  </ul>
                  {phase.dependencies?.length > 0 && (
                    <div className="source-chip">
                      <strong>Depends on:</strong> {phase.dependencies.join('; ')}
                    </div>
                  )}
                  {phase.unresolved_decisions?.length > 0 && (
                    <div className="inline-question">
                      <strong>Unresolved decisions:</strong>{' '}
                      {phase.unresolved_decisions.join(' | ')}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Explicit Assumptions */}
          <div className="bp-assumptions-box">
            <h4>
              Explicit Assumptions ({blueprint.explicit_assumptions.length})
            </h4>
            {blueprint.explicit_assumptions.length === 0 ? (
              <p className="req-rationale">
                All major architectural and delivery choices were confirmed by the stakeholder.
              </p>
            ) : (
              <ul className="bp-list">
                {blueprint.explicit_assumptions.map((asm) => (
                  <li key={asm.id}>
                    <span className="req-id">{asm.id}</span>{' '}
                    <strong>[{asm.category}]</strong> {asm.assumption}{' '}
                    <span className="source-chip">— Reason: {asm.reason}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
