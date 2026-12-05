/**
 * Helpers for exporting BriefReady analysis results as Markdown or JSON files.
 */

function slugifyFilename(name) {
  return (
    (name || 'briefready-report')
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '') || 'briefready-report'
  )
}

function triggerDownload(content, filename, mimeType) {
  const blob = new Blob([content], { type: mimeType })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

export function buildMarkdownReport(analysis) {
  const lines = [
    `# BriefReady Requirement Analysis Report`,
    ``,
    `- **Analysis ID:** ${analysis.analysis_id}`,
    `- **Project:** ${analysis.project_name}`,
    `- **Client:** ${analysis.client_name || 'Not specified'}`,
    `- **Analyzed At:** ${analysis.analyzed_at}`,
    `- **Engine:** ${analysis.engine.engine_label} (LLM: ${analysis.engine.is_llm ? 'Yes' : 'No — Rule-Based MVP'})`,
    `- **Source:** ${analysis.source.source_type === 'file' ? `${analysis.source.filename} (${analysis.source.file_format})` : 'Direct Text Input'}`,
    ``,
    `## Readiness Summary`,
    ``,
    `- **Readiness Score:** ${analysis.summary.readiness_score}/100 (${analysis.summary.readiness_status})`,
    `- **Breakdown:** ${analysis.summary.score_explanation}`,
    `- **Counts:** ${analysis.summary.confirmed_count} Confirmed | ${analysis.summary.unclear_count} Unclear | ${analysis.summary.missing_count} Missing | ${analysis.summary.question_count} Clarification Questions`,
    `- **Detected Domains:** ${analysis.summary.detected_domains.join(', ') || 'None'}`,
    `- **Covered Discovery Dimensions:** ${analysis.summary.covered_dimensions.join(', ') || 'None'}`,
    ``,
    `---`,
    ``,
    `## 1. Confirmed Requirements (${analysis.confirmed_requirements.length})`,
    ``,
  ]

  if (analysis.confirmed_requirements.length === 0) {
    lines.push(`_No explicit confirmed requirements were detected._`, ``)
  } else {
    for (const item of analysis.confirmed_requirements) {
      lines.push(
        `### ${item.id}: ${item.title}`,
        `- **Category:** ${item.category} | **Confidence:** ${item.confidence.toUpperCase()}`,
        `- **Evidence:** "${item.evidence}"`,
        `- **Rationale:** ${item.rationale}`,
        ``
      )
    }
  }

  lines.push(`## 2. Unclear Requirements (${analysis.unclear_requirements.length})`, ``)
  if (analysis.unclear_requirements.length === 0) {
    lines.push(`_No ambiguity flags detected._`, ``)
  } else {
    for (const item of analysis.unclear_requirements) {
      lines.push(
        `### ${item.id}: ${item.title}`,
        `- **Category:** ${item.category} | **Impact:** ${item.impact.toUpperCase()}`,
        `- **Evidence:** "${item.evidence}"`,
        `- **Why It Is Unclear:** ${item.ambiguity_reason}`,
        `- **Suggested Question:** ${item.clarification_question}`,
        ``
      )
    }
  }

  lines.push(`## 3. Missing Requirements (${analysis.missing_requirements.length})`, ``)
  if (analysis.missing_requirements.length === 0) {
    lines.push(`_All core discovery dimensions were covered in the brief._`, ``)
  } else {
    for (const item of analysis.missing_requirements) {
      lines.push(
        `### ${item.id}: ${item.title}`,
        `- **Category:** ${item.category} | **Priority:** ${item.priority.toUpperCase()}`,
        `- **Why It Matters:** ${item.why_it_matters}`,
        `- **Suggested Question:** ${item.clarification_question}`,
        ``
      )
    }
  }

  lines.push(`## 4. Explainable Risks & Conflicts (${(analysis.risks || []).length})`, ``)
  if (!analysis.risks || analysis.risks.length === 0) {
    lines.push(`_No major conflicts or risks flagged._`, ``)
  } else {
    for (const risk of analysis.risks) {
      lines.push(
        `### ${risk.id}: ${risk.title}`,
        `- **Type:** ${risk.risk_type} | **Severity:** ${risk.severity.toUpperCase()} | **Source:** ${risk.evidence_type}`,
        `- **Evidence / Gap:** ${risk.evidence.join(' ; ')}`,
        `- **Explanation:** ${risk.explanation}`,
        `- **Mitigation:** ${risk.mitigation}`,
        ``
      )
    }
  }

  if (analysis.resolved_clarifications && analysis.resolved_clarifications.length > 0) {
    lines.push(`## 5. Applied Stakeholder Clarifications (${analysis.resolved_clarifications.length})`, ``)
    for (const item of analysis.resolved_clarifications) {
      lines.push(
        `- **[${item.resolution_status.toUpperCase()}]** ${item.question} -> _"${item.answer}"_ (${item.resolution_note})`
      )
    }
    lines.push(``)
  }

  lines.push(`## 6. Prioritized Client Clarification Questions (${analysis.clarification_questions.length})`, ``)
  if (analysis.clarification_questions.length === 0) {
    lines.push(`_No follow-up questions needed._`, ``)
  } else {
    analysis.clarification_questions.forEach((q, index) => {
      lines.push(
        `${index + 1}. **[${q.priority.toUpperCase()} | ${q.category}]** ${q.question} _(${q.related_item_id})_`
      )
    })
    lines.push(``)
  }

  return lines.join('\n')
}

export function exportMarkdownReport(analysis) {
  const md = buildMarkdownReport(analysis)
  const slug = slugifyFilename(analysis.project_name)
  triggerDownload(md, `${slug}-briefready-report.md`, 'text/markdown;charset=utf-8')
}

export function exportJsonReport(analysis) {
  const json = JSON.stringify(analysis, null, 2)
  const slug = slugifyFilename(analysis.project_name)
  triggerDownload(json, `${slug}-briefready-report.json`, 'application/json;charset=utf-8')
}

export function exportBlueprintMarkdown(blueprint) {
  const slug = slugifyFilename(blueprint.project_name)
  triggerDownload(
    blueprint.blueprint_markdown,
    `${slug}-project-blueprint.md`,
    'text/markdown;charset=utf-8'
  )
}

export function formatQuestionsForClipboard(analysis) {
  const header = `Clarification Questions for ${analysis.project_name}${analysis.client_name ? ` (${analysis.client_name})` : ''}:\n\n`
  const body = analysis.clarification_questions
    .map((q, idx) => `${idx + 1}. [${q.priority.toUpperCase()} - ${q.category}] ${q.question}`)
    .join('\n')
  return header + body
}
