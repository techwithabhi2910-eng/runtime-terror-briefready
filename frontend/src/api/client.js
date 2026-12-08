/**
 * BriefReady API client for communicating with the FastAPI backend.
 * Uses Vite's /api dev proxy in local development, and VITE_API_BASE_URL
 * (defaulting to the Render production API) in production builds.
 */

const DEFAULT_PRODUCTION_API_BASE = 'https://briefready-api-dy4a.onrender.com'
const CONFIGURED_API_BASE = (import.meta.env.VITE_API_BASE_URL || '').trim()

export const IS_PRODUCTION_BUILD = import.meta.env.PROD

export const API_BASE = (
  CONFIGURED_API_BASE || (import.meta.env.PROD ? DEFAULT_PRODUCTION_API_BASE : '')
).replace(/\/+$/, '')

export const IS_REMOTE_API = import.meta.env.PROD || Boolean(API_BASE)
export const API_DISPLAY_TARGET =
  API_BASE || (import.meta.env.PROD ? DEFAULT_PRODUCTION_API_BASE : 'http://127.0.0.1:8000')

function buildUrl(path) {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  return `${API_BASE}${normalizedPath}`
}

async function parseResponse(response) {
  let data
  const contentType = response.headers.get('content-type') || ''

  if (contentType.includes('application/json')) {
    data = await response.json()
  } else {
    const text = await response.text()
    data = text ? { detail: text } : null
  }

  if (!response.ok) {
    const message =
      data?.detail ||
      data?.error ||
      `Request failed with status ${response.status}.`
    const error = new Error(message)
    error.status = response.status
    error.code = data?.code || 'API_ERROR'
    throw error
  }

  return data
}

async function requestJson(path, options = {}) {
  try {
    const response = await fetch(buildUrl(path), options)
    return await parseResponse(response)
  } catch (err) {
    if (err instanceof TypeError) {
      const offline = new Error(
        IS_REMOTE_API
          ? `Cannot reach the BriefReady FastAPI backend at ${API_DISPLAY_TARGET}. Verify the service is awake and allows CORS from this origin, then retry.`
          : 'Cannot reach the BriefReady FastAPI backend. Start it locally on http://127.0.0.1:8000 and retry.'
      )
      offline.code = 'BACKEND_UNREACHABLE'
      throw offline
    }
    throw err
  }
}

export function checkBackendHealth() {
  return requestJson('/api/health')
}

export function fetchSampleBriefs() {
  return requestJson('/api/samples')
}

export function analyzeBriefText({ projectName, clientName, briefText }) {
  return requestJson('/api/analyze', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      project_name: projectName || null,
      client_name: clientName || null,
      brief_text: briefText,
    }),
  })
}

export function analyzeBriefFile({ file, projectName, clientName }) {
  const formData = new FormData()
  formData.append('file', file)
  if (projectName && projectName.trim()) {
    formData.append('project_name', projectName.trim())
  }
  if (clientName && clientName.trim()) {
    formData.append('client_name', clientName.trim())
  }

  return requestJson('/api/analyze-file', {
    method: 'POST',
    body: formData,
  })
}

export function clarifyRequirements({
  analysisId,
  answers,
  briefText,
  projectName,
  clientName,
}) {
  return requestJson('/api/clarify', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      analysis_id: analysisId,
      answers,
      brief_text: briefText || null,
      project_name: projectName || null,
      client_name: clientName || null,
    }),
  })
}

export function generateProjectBlueprint({
  analysisId,
  briefText,
  projectName,
  clientName,
}) {
  return requestJson('/api/blueprint', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      analysis_id: analysisId || null,
      brief_text: briefText || null,
      project_name: projectName || null,
      client_name: clientName || null,
    }),
  })
}
