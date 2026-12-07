import { useCallback, useEffect, useState } from 'react'
import { AlertCircle } from 'lucide-react'
import {
  analyzeBriefFile,
  analyzeBriefText,
  checkBackendHealth,
  clarifyRequirements,
  fetchSampleBriefs,
  generateProjectBlueprint,
} from './api/client'
import { BlueprintPanel } from './components/BlueprintPanel'
import { BriefInputPanel } from './components/BriefInputPanel'
import { ClarificationWorkspace } from './components/ClarificationWorkspace'
import { ExportCenterPanel } from './components/ExportCenterPanel'
import { HistoryPanel } from './components/HistoryPanel'
import { NextStepsBar } from './components/NextStepsBar'
import { ReadinessCard } from './components/ReadinessCard'
import { RequirementColumns } from './components/RequirementColumns'
import { RisksPanel } from './components/RisksPanel'
import { SettingsPanel } from './components/SettingsPanel'
import { Sidebar } from './components/Sidebar'
import { WorkspaceHeader } from './components/WorkspaceHeader'
import { exportMarkdownReport } from './utils/exportReport'
import './App.css'

const HISTORY_STORAGE_KEY = 'briefready_history_v1'

function loadStoredHistory() {
  try {
    const raw = localStorage.getItem(HISTORY_STORAGE_KEY)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

function saveStoredHistory(entries) {
  try {
    localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(entries.slice(0, 15)))
  } catch {
    // Ignore storage quota errors
  }
}

const PAGE_HEADERS = {
  blueprints: {
    eyebrow: 'AUTOMATED ARCHITECTURE & SCOPE SYNTHESIS',
    title: 'Project Blueprints',
    subtitle: 'Architecture recommendations, separated constraints, data entities, and 6-stage roadmap.',
  },
  clarifications: {
    eyebrow: 'INTERACTIVE REQUIREMENT CLARIFICATION ENGINE',
    title: 'Clarification Workspace',
    subtitle: 'Resolve open client questions to update confirmed scope, risks, and readiness score.',
  },
  risks: {
    eyebrow: 'EXPLAINABLE RISK & CONFLICT DETECTION',
    title: 'Risk Assessment',
    subtitle: 'Evidence-backed requirement conflicts and missing-information exposure flags.',
  },
  history: {
    eyebrow: 'SESSION ARCHIVE',
    title: 'Analysis History',
    subtitle: 'Reopen previously analyzed briefs, clarifications, and generated blueprints.',
  },
  exports: {
    eyebrow: 'STAKEHOLDER DELIVERABLES',
    title: 'Export Center',
    subtitle: 'Download structured Markdown reports, raw JSON payloads, and technical blueprints.',
  },
  settings: {
    eyebrow: 'SYSTEM DIAGNOSTICS & ENGINE CONFIG',
    title: 'Settings',
    subtitle: 'Inspect FastAPI connection health, rule-based engine disclosure, and session storage.',
  },
}

function App() {
  const [activePage, setActivePage] = useState('workspace')
  const [mobileNavOpen, setMobileNavOpen] = useState(false)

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

  const [history, setHistory] = useState(() => loadStoredHistory())

  const upsertHistory = useCallback((nextAnalysis, nextBlueprint = null) => {
    setHistory((prev) => {
      const filtered = prev.filter((item) => item.analysis.analysis_id !== nextAnalysis.analysis_id)
      const existing = prev.find((item) => item.analysis.analysis_id === nextAnalysis.analysis_id)
      const entry = {
        analysis: nextAnalysis,
        blueprint: nextBlueprint ?? existing?.blueprint ?? null,
        savedAt: new Date().toISOString(),
      }
      const updated = [entry, ...filtered].slice(0, 15)
      saveStoredHistory(updated)
      return updated
    })
  }, [])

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

  function handleNavigate(page) {
    setActivePage(page)
    setMobileNavOpen(false)
  }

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
      upsertHistory(result, null)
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
      upsertHistory(updated, null)
      return true
    } catch (err) {
      setErrorMessage(err.message || 'Failed to apply clarifications.')
      return false
    } finally {
      setIsClarifying(false)
    }
  }

  async function handleGenerateBlueprint(navigateToBlueprints = false) {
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
      upsertHistory(analysis, generated)
      if (navigateToBlueprints) {
        setActivePage('blueprints')
      }
    } catch (err) {
      setBlueprintError(err.message || 'Failed to generate project blueprint.')
      if (navigateToBlueprints) {
        setActivePage('blueprints')
      }
    } finally {
      setIsGeneratingBlueprint(false)
    }
  }

  function handleSelectHistoryEntry(entry) {
    setAnalysis(entry.analysis)
    setBlueprint(entry.blueprint || null)
    setProjectName(entry.analysis.project_name || '')
    setClientName(entry.analysis.client_name || '')
    setErrorMessage('')
    setBlueprintError('')
    setActivePage('workspace')
  }

  function handleClearHistory() {
    setHistory([])
    saveStoredHistory([])
  }

  const pageMeta = PAGE_HEADERS[activePage]

  return (
    <div className="editorial-shell">
      <Sidebar
        activePage={activePage}
        onNavigate={handleNavigate}
        mobileOpen={mobileNavOpen}
        onToggleMobile={() => setMobileNavOpen((prev) => !prev)}
        historyCount={history.length}
        hasBlueprint={Boolean(blueprint)}
      />

      <main className="editorial-main">
        <div className="paper-grain-overlay" aria-hidden="true" />

        <div className="workspace-container">
          <WorkspaceHeader
            eyebrow={
              activePage === 'workspace'
                ? 'AI-POWERED BRIEF ANALYSIS'
                : pageMeta?.eyebrow || 'BRIEFREADY'
            }
            healthStatus={healthStatus}
            healthData={healthData}
            isCheckingHealth={isCheckingHealth}
            onRecheckHealth={loadHealthAndSamples}
            onOpenSettings={() => handleNavigate('settings')}
            showHero={activePage === 'workspace'}
            pageTitle={pageMeta?.title}
            pageSubtitle={pageMeta?.subtitle}
          />

          {errorMessage && (
            <div className="editorial-alert alert-coral" role="alert">
              <AlertCircle size={17} />
              <span>
                <strong>Error:</strong> {errorMessage}
              </span>
            </div>
          )}

          {activePage === 'workspace' && (
            <div className="workspace-body">
              <section className="workspace-top-grid" aria-label="Brief input and readiness">
                <BriefInputPanel
                  inputMode={inputMode}
                  onInputModeChange={setInputMode}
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

                <ReadinessCard analysis={analysis} isAnalyzing={isAnalyzing} />
              </section>

              <RequirementColumns analysis={analysis} />

              <NextStepsBar
                analysis={analysis}
                isGeneratingBlueprint={isGeneratingBlueprint}
                onOpenClarifications={() => handleNavigate('clarifications')}
                onOpenRisks={() => handleNavigate('risks')}
                onGenerateAndOpenBlueprint={() => handleGenerateBlueprint(true)}
                onExportReport={() => analysis && exportMarkdownReport(analysis)}
              />
            </div>
          )}

          {activePage === 'clarifications' && (
            <ClarificationWorkspace
              analysis={analysis}
              isClarifying={isClarifying}
              onSubmitClarifications={handleSubmitClarifications}
              onBackToWorkspace={() => handleNavigate('workspace')}
            />
          )}

          {activePage === 'risks' && (
            <RisksPanel
              analysis={analysis}
              onBackToWorkspace={() => handleNavigate('workspace')}
            />
          )}

          {activePage === 'blueprints' && (
            <BlueprintPanel
              analysis={analysis}
              blueprint={blueprint}
              isGenerating={isGeneratingBlueprint}
              errorMessage={blueprintError}
              onGenerateBlueprint={() => handleGenerateBlueprint(false)}
              onBackToWorkspace={() => handleNavigate('workspace')}
            />
          )}

          {activePage === 'history' && (
            <HistoryPanel
              history={history}
              activeAnalysisId={analysis?.analysis_id}
              onSelectEntry={handleSelectHistoryEntry}
              onClearHistory={handleClearHistory}
              onGoToWorkspace={() => handleNavigate('workspace')}
            />
          )}

          {activePage === 'exports' && (
            <ExportCenterPanel
              analysis={analysis}
              blueprint={blueprint}
              isGeneratingBlueprint={isGeneratingBlueprint}
              onGenerateBlueprint={() => handleGenerateBlueprint(false)}
              onBackToWorkspace={() => handleNavigate('workspace')}
            />
          )}

          {activePage === 'settings' && (
            <SettingsPanel
              healthStatus={healthStatus}
              healthData={healthData}
              isCheckingHealth={isCheckingHealth}
              onRecheckHealth={loadHealthAndSamples}
              historyCount={history.length}
              onClearHistory={handleClearHistory}
            />
          )}
        </div>
      </main>
    </div>
  )
}

export default App
