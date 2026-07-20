// Thin client for the NeuroGaze FastAPI backend.
// In dev, Vite proxies /api -> backend (see vite.config.js). In prod set VITE_API_URL.
const BASE = import.meta.env.VITE_API_URL || ''

async function j(path, opts) {
  const res = await fetch(BASE + path, opts)
  if (!res.ok) {
    const text = await res.text().catch(() => '')
    throw new Error(`${res.status} ${res.statusText}: ${text}`)
  }
  return res.json()
}

export const api = {
  health: () => j('/api/health'),
  config: () => j('/api/config'),
  score: (payload) =>
    j('/api/score', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  demo: (profile, platform = 'web') =>
    j(`/api/demo/${profile}?platform=${platform}`, { method: 'POST' }),
  sessions: () => j('/api/sessions'),
  session: (id) => j(`/api/sessions/${id}`),
  reportUrl: (id) => `${BASE}/api/sessions/${id}/report.pdf`,
}
