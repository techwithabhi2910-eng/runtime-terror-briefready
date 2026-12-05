import { useRef, useState } from 'react'
import {
  ArrowRight,
  FileText,
  FileUp,
  Layers,
  Loader2,
  Sparkles,
  Trash2,
  Upload,
  X,
} from 'lucide-react'

const SUPPORTED_EXTENSIONS = '.txt,.md,.markdown,.csv,.json'

export function BriefInputPanel({
  inputMode,
  onInputModeChange,
  projectName,
  onProjectNameChange,
  clientName,
  onClientNameChange,
  briefText,
  onBriefTextChange,
  selectedFile,
  onSelectFile,
  samples,
  onApplySample,
  onSubmit,
  onClear,
  isAnalyzing,
  isBackendOnline,
}) {
  const fileInputRef = useRef(null)
  const [isDragging, setIsDragging] = useState(false)

  const trimmedLength = briefText.trim().length
  const meaningfulWords = (briefText.match(/[A-Za-z0-9]{2,}/g) || []).length
  const wordCount = briefText.trim() ? briefText.trim().split(/\s+/).length : 0

  const canSubmit =
    !isAnalyzing &&
    (inputMode === 'text'
      ? trimmedLength >= 15 && meaningfulWords >= 3
      : Boolean(selectedFile))

  function handleFileChange(event) {
    const file = event.target.files?.[0]
    if (file) {
      onSelectFile(file)
    }
  }

  function handleDrop(event) {
    event.preventDefault()
    setIsDragging(false)
    const file = event.dataTransfer.files?.[0]
    if (file) {
      onSelectFile(file)
    }
  }

  function formatBytes(bytes) {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
  }

  return (
    <section className="input-grid" aria-label="Project brief input">
      <div className="card input-card">
        <div className="card-header-row">
          <div>
            <h1 className="card-title">Analyze Client Project Brief</h1>
            <p className="card-subtitle">
              Paste an unstructured email, chat dump, or specification file to classify{' '}
              <span className="text-confirmed">Confirmed</span>,{' '}
              <span className="text-unclear">Unclear</span>, and{' '}
              <span className="text-missing">Missing</span> requirements.
            </p>
          </div>

          <div className="mode-tabs" role="tablist" aria-label="Input mode">
            <button
              type="button"
              role="tab"
              aria-selected={inputMode === 'text'}
              className={`mode-tab ${inputMode === 'text' ? 'active' : ''}`}
              onClick={() => onInputModeChange('text')}
            >
              <FileText size={15} />
              <span>Paste Brief</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={inputMode === 'file'}
              className={`mode-tab ${inputMode === 'file' ? 'active' : ''}`}
              onClick={() => onInputModeChange('file')}
            >
              <FileUp size={15} />
              <span>Upload Document</span>
            </button>
          </div>
        </div>

        <form onSubmit={onSubmit} className="brief-form">
          <div className="meta-fields">
            <label className="field">
              <span className="field-label">Project Name (optional)</span>
              <input
                type="text"
                className="text-input"
                placeholder="e.g., Northstar Client Portal"
                value={projectName}
                onChange={(e) => onProjectNameChange(e.target.value)}
                maxLength={120}
              />
            </label>
            <label className="field">
              <span className="field-label">Client / Stakeholder (optional)</span>
              <input
                type="text"
                className="text-input"
                placeholder="e.g., Acme Corp"
                value={clientName}
                onChange={(e) => onClientNameChange(e.target.value)}
                maxLength={120}
              />
            </label>
          </div>

          {inputMode === 'text' ? (
            <div className="field">
              <div className="textarea-header">
                <span className="field-label">Unstructured Client Request</span>
                <span className="char-counter">
                  {wordCount} words · {trimmedLength} chars
                  {trimmedLength > 0 && (trimmedLength < 15 || meaningfulWords < 3) && (
                    <span className="counter-warn"> (min 15 chars &amp; 3 words)</span>
                  )}
                </span>
              </div>
              <textarea
                className="brief-textarea"
                rows={9}
                placeholder="Paste client emails, meeting notes, or bulleted feature ideas here..."
                value={briefText}
                onChange={(e) => onBriefTextChange(e.target.value)}
              />
            </div>
          ) : (
            <div className="field">
              <span className="field-label">
                Upload Requirement File (<code>.txt</code>, <code>.md</code>,{' '}
                <code>.csv</code>, <code>.json</code> — max 2 MB)
              </span>
              <div
                className={`dropzone ${isDragging ? 'dragging' : ''} ${
                  selectedFile ? 'has-file' : ''
                }`}
                onDragOver={(e) => {
                  e.preventDefault()
                  setIsDragging(true)
                }}
                onDragLeave={() => setIsDragging(false)}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault()
                    fileInputRef.current?.click()
                  }
                }}
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept={SUPPORTED_EXTENSIONS}
                  className="hidden-file-input"
                  onChange={handleFileChange}
                />
                {selectedFile ? (
                  <div className="selected-file-box" onClick={(e) => e.stopPropagation()}>
                    <div className="selected-file-info">
                      <FileText size={22} className="file-icon" />
                      <div>
                        <div className="selected-file-name">{selectedFile.name}</div>
                        <div className="selected-file-meta">
                          {formatBytes(selectedFile.size)} · Ready to extract & analyze
                        </div>
                      </div>
                    </div>
                    <button
                      type="button"
                      className="btn-icon"
                      onClick={() => {
                        onSelectFile(null)
                        if (fileInputRef.current) {
                          fileInputRef.current.value = ''
                        }
                      }}
                      aria-label="Remove selected file"
                    >
                      <X size={16} />
                    </button>
                  </div>
                ) : (
                  <div className="dropzone-prompt">
                    <div className="dropzone-icon-wrap">
                      <Upload size={22} />
                    </div>
                    <p className="dropzone-title">
                      Drag and drop a client brief file here, or click to browse
                    </p>
                    <p className="dropzone-hint">
                      Parsed cleanly on the FastAPI backend via modular DocumentProcessor
                    </p>
                  </div>
                )}
              </div>
            </div>
          )}

          <div className="form-footer">
            <div className="form-actions">
              <button
                type="submit"
                className="btn btn-primary"
                disabled={!canSubmit}
              >
                {isAnalyzing ? (
                  <>
                    <Loader2 size={16} className="spin" />
                    <span>Analyzing Requirements…</span>
                  </>
                ) : (
                  <>
                    <Sparkles size={16} />
                    <span>Analyze Brief</span>
                    <ArrowRight size={15} />
                  </>
                )}
              </button>

              <button
                type="button"
                className="btn btn-ghost"
                onClick={onClear}
                disabled={isAnalyzing}
              >
                <Trash2 size={15} />
                <span>Clear</span>
              </button>
            </div>

            {!isBackendOnline && (
              <span className="offline-hint">
                Backend looks offline — start FastAPI on port 8000 before running analysis.
              </span>
            )}
          </div>
        </form>
      </div>

      <aside className="card samples-card" aria-label="Sample briefs and architecture info">
        <div className="samples-header">
          <Layers size={17} />
          <h2>Try Sample Client Briefs</h2>
        </div>
        <p className="samples-subtext">
          Load a realistic brief to test live rule-based classification across different readiness levels.
        </p>

        <div className="sample-list">
          {samples.length === 0 ? (
            <div className="sample-empty">
              Connect to the FastAPI backend to load live sample briefs, or paste your own text on the left.
            </div>
          ) : (
            samples.map((sample) => (
              <button
                key={sample.id}
                type="button"
                className="sample-item"
                onClick={() => onApplySample(sample)}
              >
                <div className="sample-item-top">
                  <span className="sample-item-title">{sample.title}</span>
                  <span className="sample-tag">{sample.tag}</span>
                </div>
                <p className="sample-item-desc">{sample.description}</p>
              </button>
            ))
          )}
        </div>

        <div className="architecture-note">
          <h3>Transparent MVP Architecture</h3>
          <ul>
            <li>
              <strong>Active:</strong> Deterministic clause parser, ambiguity detector, 10-point discovery gap analyzer, and scoring engine.
            </li>
            <li>
              <strong>Planned:</strong> Pluggable <code>GeminiRequirementAnalyzer</code> via <code>BaseRequirementAnalyzer</code> when API budget is available.
            </li>
          </ul>
        </div>
      </aside>
    </section>
  )
}
