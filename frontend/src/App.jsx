import { useCallback, useEffect, useState } from 'react'
import { AlertCircle, CheckCircle2, FileSearch, Loader2, RefreshCw } from 'lucide-react'
import {
  analyzeBriefFile,
  analyzeBriefText,
  checkBackendHealth,
  clarifyRequirements,
  fetchSampleBriefs,
  generateProjectBlueprint,
} from './api/client'
import { AnalysisDashboard } from './components/AnalysisDashboard'
import { BriefInputPanel } from './components/BriefInputPanel'
import { HeaderBar } from './components/HeaderBar'
import { exportJsonReport, exportMarkdownReport } from './utils/exportReport'
import './App.css'

function App() {
  const [healthStatus, setHealthStatus] = useState('checking')
  const [healthData, setHealthData] = useState(null)
  const [isCheckingHealth, setIsCheckingHealth] = useState(false)

  const [samples, setSamples] = useState([])
  const [inputMode, setInputMode] = useState('text')
  const [projectName, setProjectName] = useState('')
  const [clientName, setClientName] = useState('')
  const [briefText, setBriefText] = useState('')
  const [selectedFile, setSelectedFile] = useState(null)

  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [isClarifying, setIsClarifying] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [analysis, setAnalysis] = useState(null)

  const [blueprint, setBlueprint] = useState(null)
  const [isGeneratingBlueprint, setIsGeneratingBlueprint] = useState(false)
  const [blueprintError, setBlueprintError] = useState('')

  const fetchHealthAndSamples = useCallback(async () => {
    const health = await checkBackendHealth()
    const sampleList = await fetchSampleBriefs().catch(() => null)
    return { health, sampleList }
  }, [])

  const loadHealthAndSamples = useCallback(async () => {
    setIsCheckingHealth(true)
    try {
      const { health, sampleList } = await fetchHealthAndSamples()
      setHealthData(health)
      setHealthStatus('online')
      if (sampleList) {
        setSamples(sampleList)
      }
    } catch {
      setHealthData(null)
      setHealthStatus('offline')
    } finally {
      setIsCheckingHealth(false)
    }
  }, [fetchHealthAndSamples])

  useEffect(() => {
    let active = true
    fetchHealthAndSamples()
      .then(({ health, sampleList }) => {
        if (!active) return
        setHealthData(health)
        setHealthStatus('online')
        if (sampleList) {
          setSamples(sampleList)
        }
      })
      .catch(() => {
        if (!active) return
        setHealthData(null)
        setHealthStatus('offline')
      })
    return () => {
      active = false
    }
  }, [fetchHealthAndSamples])

  function handleApplySample(sample) {
    setInputMode('text')
    setProjectName(sample.title)
    setClientName(sample.client_name)
    setBriefText(sample.brief_text)
    setSelectedFile(null)
    setErrorMessage('')
  }

  function handleClear() {
    setProjectName('')
    setClientName('')
    setBriefText('')
    setSelectedFile(null)
    setErrorMessage('')
    setAnalysis(null)
    setBlueprint(null)
    setBlueprintError('')
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setErrorMessage('')
    setBlueprint(null)
    setBlueprintError('')
    setIsAnalyzing(true)

    try {
      let result
      if (inputMode === 'file') {
        if (!selectedFile) {
          throw new Error('Please choose a document (.txt, .md, .csv, or .json) to analyze.')
        }
        result = await analyzeBriefFile({
          file: selectedFile,
          projectName,
          clientName,
        })
      } else {
        result = await analyzeBriefText({
          projectName,
          clientName,
          briefText,
        })
      }
      setAnalysis(result)
      if (healthStatus !== 'online') {
        loadHealthAndSamples()
      }
    } catch (err) {
      setErrorMessage(err.message || 'Analysis failed. Please verify your input and try again.')
    } finally {
      setIsAnalyzing(false)
    }
  }

  async function handleSubmitClarifications(answers) {
    if (!analysis) return false
    setErrorMessage('')
    setIsClarifying(true)
    try {
      const updated = await clarifyRequirements({
        analysisId: analysis.analysis_id,
        answers,
        briefText: inputMode === 'text' ? briefText : null,
        projectName,
        clientName,
      })
      setAnalysis(updated)
      return true
    } catch (err) {
      setErrorMessage(err.message || 'Failed to apply clarifications.')
      return false
    } finally {
      setIsClarifying(false)
    }
  }

  async function handleGenerateBlueprint() {
    if (!analysis) return
    setBlueprintError('')
    setIsGeneratingBlueprint(true)
    try {
      const generated = await generateProjectBlueprint({
        analysisId: analysis.analysis_id,
        briefText: inputMode === 'text' ? briefText : null,
        projectName: analysis.project_name,
        clientName: analysis.client_name,
      })
      setBlueprint(generated)
    } catch (err) {
      setBlueprintError(err.message || 'Failed to generate project blueprint.')
    } finally {
      setIsGeneratingBlueprint(false)
    }
  }

  return (
    <div className="app-shell">
      <HeaderBar
        healthStatus={healthStatus}
        healthData={healthData}
        isCheckingHealth={isCheckingHealth}
        onRecheckHealth={loadHealthAndSamples}
        analysis={analysis}
        onExportMarkdown={() => analysis && exportMarkdownReport(analysis)}
        onExportJson={() => analysis && exportJsonReport(analysis)}
      />

      <main className="main-container">
        {healthStatus === 'offline' && (
          <div className="alert-banner alert-warning" role="status">
            <AlertCircle size={18} />
            <div className="alert-content">
              <strong>FastAPI backend is not reachable yet.</strong> Start it from{' '}
              <code>backend/</code> with{' '}
              <code>uvicorn app.main:app --reload --port 8000</code>, then click Re-check.
            </div>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={loadHealthAndSamples}
              disabled={isCheckingHealth}
            >
              <RefreshCw size={13} className={isCheckingHealth ? 'spin' : ''} />
              <span>Re-check</span>
            </button>
          </div>
        )}

        <BriefInputPanel
          inputMode={inputMode}
          onInputModeChange={(mode) => {
            setInputMode(mode)
            setErrorMessage('')
          }}
          projectName={projectName}
          onProjectNameChange={setProjectName}
          clientName={clientName}
          onClientNameChange={setClientName}
          briefText={briefText}
          onBriefTextChange={setBriefText}
          selectedFile={selectedFile}
          onSelectFile={(file) => {
            setSelectedFile(file)
            setErrorMessage('')
          }}
          samples={samples}
          onApplySample={handleApplySample}
          onSubmit={handleSubmit}
          onClear={handleClear}
          isAnalyzing={isAnalyzing}
          isBackendOnline={healthStatus === 'online'}
        />

        {errorMessage && (
          <div className="alert-banner alert-error" role="alert">
            <AlertCircle size={18} />
            <div className="alert-content">
              <strong>Analysis Error:</strong> {errorMessage}
            </div>
          </div>
        )}

        {isAnalyzing && (
          <div className="card loading-state" role="status" aria-live="polite">
            <Loader2 size={28} className="spin loading-spinner" />
            <div>
              <h3>Running Requirement Classification…</h3>
              <p>
                Parsing clauses, detecting ambiguous phrasing, auditing 10 discovery dimensions, flagging risks, and synthesizing clarification questions.
              </p>
            </div>
          </div>
        )}

        {!isAnalyzing && !analysis && (
          <div className="card empty-dashboard-card">
            <div className="empty-dashboard-icon">
              <FileSearch size={26} />
            </div>
            <h2>Ready to Structure Your Next Client Request</h2>
            <p>
              Paste an unstructured brief or upload a <code>.txt</code>, <code>.md</code>, <code>.csv</code>, or <code>.json</code> file above. BriefReady extracts explicit requirements, flags risks &amp; conflicts, clarifies open questions interactively, and generates an engineering blueprint.
            </p>
            <div className="empty-highlights">
              <span>
                <CheckCircle2 size={15} /> Zero paid APIs required
              </span>
              <span>
                <CheckCircle2 size={15} /> Interactive clarification &amp; live re-scoring
              </span>
              <span>
                <CheckCircle2 size={15} /> Explainable risks &amp; project blueprint
              </span>
            </div>
          </div>
        )}

        {!isAnalyzing && analysis && (
          <AnalysisDashboard
            analysis={analysis}
            onExportMarkdown={() => exportMarkdownReport(analysis)}
            onExportJson={() => exportJsonReport(analysis)}
            onSubmitClarifications={handleSubmitClarifications}
            isClarifying={isClarifying}
            blueprint={blueprint}
            isGeneratingBlueprint={isGeneratingBlueprint}
            blueprintError={blueprintError}
            onGenerateBlueprint={handleGenerateBlueprint}
          />
        )}
      </main>

      <footer className="app-footer">
        <div className="footer-inner">
          <span>
            <strong>BriefReady</strong> · Team <strong>Runtime Terror</strong> (Abhinav Mohan &amp; Abhishek Singh)
          </span>
          <span>
            Round 2 Hackathon Build · Rule-Based MVP with modular LLM-ready interface
          </span>
        </div>
      </footer>
    </div>
  )
}

export default App
