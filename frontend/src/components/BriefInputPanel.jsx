import { useRef, useState } from 'react'
import {
  ArrowRight,
  ChevronDown,
  ChevronUp,
  FileText,
  Layers,
  Loader2,
  Paperclip,
  Sparkles,
  X,
} from 'lucide-react'
import { API_DISPLAY_TARGET, IS_REMOTE_API } from '../api/client'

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
  const [showSamplePicker, setShowSamplePicker] = useState(false)
  const [showMetaInputs, setShowMetaInputs] = useState(false)

  const trimmedLength = briefText.trim().length
  const meaningfulWords = (briefText.match(/[A-Za-z0-9]{2,}/g) || []).length

  const canSubmit =
    !isAnalyzing &&
    (inputMode === 'text'
      ? trimmedLength >= 15 && meaningfulWords >= 3
      : Boolean(selectedFile))

  function handleFileChange(event) {
    const file = event.target.files?.[0]
    if (file) {
      onInputModeChange('file')
      onSelectFile(file)
    }
  }

  function handleDrop(event) {
    event.preventDefault()
    setIsDragging(false)
    const file = event.dataTransfer.files?.[0]
    if (file) {
      onInputModeChange('file')
      onSelectFile(file)
    }
  }

  function formatBytes(bytes) {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
  }

  return (
    <div
      className={`editorial-card brief-card ${isDragging ? 'card-dragging' : ''}`}
      onDragOver={(e) => {
        e.preventDefault()
        setIsDragging(true)
      }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={handleDrop}
    >
      <div className="editorial-card-head">
        <div className="card-heading-wrap">
          <FileText size={18} strokeWidth={1.8} className="card-heading-icon" />
          <h2 className="editorial-card-title">Client Brief</h2>
        </div>

        <p className="card-head-hint">
          Paste a brief, upload a file or{' '}
          <button
            type="button"
            className="inline-coral-link"
            onClick={() => setShowSamplePicker((prev) => !prev)}
          >
            try a sample
          </button>
        </p>
      </div>

      {/* Sample Brief Selector Drawer (populated dynamically from GET /api/samples) */}
      {showSamplePicker && (
        <div className="sample-picker-drawer" role="region" aria-label="Sample client briefs">
          <div className="sample-picker-head">
            <span>Select a sample brief to load:</span>
            <button
              type="button"
              className="btn-icon-tiny"
              onClick={() => setShowSamplePicker(false)}
              aria-label="Close sample selector"
            >
              <X size={14} />
            </button>
          </div>
          {samples.length === 0 ? (
            <p className="sample-picker-empty">
              {IS_REMOTE_API
                ? `Backend unavailable — could not reach ${API_DISPLAY_TARGET} to load live sample briefs.`
                : 'Backend offline — start FastAPI on port 8000 to load live sample briefs.'}
            </p>
          ) : (
            <div className="sample-picker-grid">
              {samples.map((sample) => (
                <button
                  key={sample.id}
                  type="button"
                  className="sample-picker-item"
                  onClick={() => {
                    onApplySample(sample)
                    setShowSamplePicker(false)
                  }}
                >
                  <div className="sample-picker-top">
                    <strong>{sample.title}</strong>
                    <span className="sample-pill-tag">{sample.tag}</span>
                  </div>
                  <span>{sample.description}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      <form onSubmit={onSubmit} className="brief-card-form">
        <input
          ref={fileInputRef}
          type="file"
          accept={SUPPORTED_EXTENSIONS}
          className="hidden-file-input"
          onChange={handleFileChange}
        />

        {inputMode === 'file' && selectedFile ? (
          <div className="uploaded-file-frame">
            <div className="uploaded-file-details">
              <FileText size={22} className="uploaded-file-icon" />
              <div>
                <div className="uploaded-file-name">{selectedFile.name}</div>
                <div className="uploaded-file-meta">
                  {formatBytes(selectedFile.size)} · Ready to extract &amp; analyze via FastAPI
                </div>
              </div>
            </div>
            <button
              type="button"
              className="btn-icon-outline"
              onClick={() => {
                onSelectFile(null)
                onInputModeChange('text')
                if (fileInputRef.current) {
                  fileInputRef.current.value = ''
                }
              }}
              aria-label="Remove uploaded file and switch to text input"
              title="Remove file"
            >
              <X size={15} />
            </button>
          </div>
        ) : (
          <div className="textarea-frame">
            <textarea
              className="editorial-textarea"
              rows={7}
              placeholder="Paste unstructured client emails, project ideas, or drop a .txt, .md, .csv, or .json brief here..."
              aria-label="Client brief text"
              value={briefText}
              onChange={(e) => {
                if (inputMode !== 'text') onInputModeChange('text')
                onBriefTextChange(e.target.value)
              }}
            />
            {trimmedLength > 0 && (trimmedLength < 15 || meaningfulWords < 3) && (
              <div className="textarea-validation-note">
                Minimum 15 characters and 3 meaningful words required ({trimmedLength} chars).
              </div>
            )}
          </div>
        )}

        {/* Compact Optional Project / Client Metadata Toggle */}
        <div className="meta-toggle-row">
          <button
            type="button"
            className="meta-toggle-btn"
            onClick={() => setShowMetaInputs((prev) => !prev)}
          >
            {showMetaInputs ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
            <span>
              {projectName || clientName
                ? `Project: ${projectName || 'Auto-detect'} · Client: ${clientName || 'Optional'}`
                : 'Optional: Project & Client Name'}
            </span>
          </button>

          {(briefText || selectedFile || projectName || clientName) && (
            <button
              type="button"
              className="meta-clear-link"
              onClick={onClear}
              disabled={isAnalyzing}
            >
              Clear
            </button>
          )}
        </div>

        {showMetaInputs && (
          <div className="editorial-meta-fields">
            <input
              type="text"
              className="editorial-input"
              placeholder="Project Name (optional)"
              aria-label="Project Name"
              value={projectName}
              onChange={(e) => onProjectNameChange(e.target.value)}
              maxLength={120}
            />
            <input
              type="text"
              className="editorial-input"
              placeholder="Client / Stakeholder (optional)"
              aria-label="Client Name"
              value={clientName}
              onChange={(e) => onClientNameChange(e.target.value)}
              maxLength={120}
            />
          </div>
        )}

        <div className="brief-card-actions">
          <div className="brief-secondary-actions">
            <button
              type="button"
              className="btn-editorial-outline"
              onClick={() => fileInputRef.current?.click()}
              disabled={isAnalyzing}
            >
              <Paperclip size={15} />
              <span>Upload File</span>
            </button>

            <button
              type="button"
              className="btn-editorial-outline"
              onClick={() => setShowSamplePicker((prev) => !prev)}
              disabled={isAnalyzing}
            >
              <Layers size={15} />
              <span>Use Sample</span>
            </button>
          </div>

          <button
            type="submit"
            className="btn-editorial-coral"
            disabled={!canSubmit}
          >
            {isAnalyzing ? (
              <>
                <Loader2 size={15} className="spin" />
                <span>Analyzing…</span>
              </>
            ) : (
              <>
                <Sparkles size={15} />
                <span>Analyze Brief</span>
                <ArrowRight size={15} />
              </>
            )}
          </button>
        </div>

        {!isBackendOnline && (
          <p className="brief-offline-note">
            {IS_REMOTE_API ? (
              <>
                Backend API (<code>{API_DISPLAY_TARGET}</code>) is unreachable — verify the service is awake and CORS is enabled.
              </>
            ) : (
              <>
                Backend API looks offline — start FastAPI on <code>127.0.0.1:8000</code> before analyzing.
              </>
            )}
          </p>
        )}
      </form>
    </div>
  )
}
