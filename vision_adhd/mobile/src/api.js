import Constants from 'expo-constants'

// The backend URL. A phone cannot reach the dev machine's "localhost", so on a
// real device set this to your computer's LAN IP (e.g. http://192.168.1.20:8000)
// via the `extra.apiUrl` field in app.json, or edit the fallback below.
export const API_URL =
  Constants.expoConfig?.extra?.apiUrl ||
  Constants.manifest?.extra?.apiUrl ||
  'http://localhost:8000'

async function j(path, opts) {
  const res = await fetch(API_URL + path, opts)
  if (!res.ok) {
    const text = await res.text().catch(() => '')
    throw new Error(`${res.status}: ${text}`)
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
  demo: (profile, platform = 'mobile') =>
    j(`/api/demo/${profile}?platform=${platform}`, { method: 'POST' }),
  sessions: () => j('/api/sessions'),
  reportUrl: (id) => `${API_URL}/api/sessions/${id}/report.pdf`,
}
