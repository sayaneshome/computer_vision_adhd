import React, { useEffect, useRef, useState } from 'react'
import { View, Text, ActivityIndicator, StyleSheet } from 'react-native'
import { StatusBar } from 'expo-status-bar'
import { useCameraPermissions } from 'expo-camera'
import { C } from './src/theme'
import { api, API_URL } from './src/api'
import { DemoEngine } from './src/gaze'
import Welcome from './src/screens/Welcome'
import Session from './src/screens/Session'
import Results from './src/screens/Results'

export default function App() {
  const [phase, setPhase] = useState('welcome') // welcome | session | results | error
  const [cfg, setCfg] = useState(null)
  const [mlLoaded, setMlLoaded] = useState(false)
  const [error, setError] = useState(null)
  const [opts, setOpts] = useState({ useCamera: true, adhd: false })
  const [result, setResult] = useState(null)
  const [camPerm, requestCamPerm] = useCameraPermissions()
  const engineRef = useRef(null)

  useEffect(() => {
    api.config().then(setCfg).catch((e) =>
      setError(`Can't reach backend at ${API_URL}. Set extra.apiUrl in app.json to your computer's LAN IP. (${e.message})`)
    )
    api.health().then((h) => setMlLoaded(!!h.ml_loaded)).catch(() => {})
  }, [])

  async function handleStart({ useCamera, adhd }) {
    setOpts({ useCamera, adhd })
    if (useCamera && !camPerm?.granted) {
      const res = await requestCamPerm()
      // proceed regardless; if denied we just hide the camera PIP
      if (!res.granted) setOpts({ useCamera: false, adhd })
    }
    engineRef.current = new DemoEngine(adhd)
    setPhase('session')
  }

  async function handleComplete(payload) {
    try {
      const res = await api.score(payload)
      engineRef.current?.stop()
      setResult(res)
      setPhase('results')
    } catch (e) {
      setError('Scoring failed: ' + e.message)
      setPhase('welcome')
    }
  }

  function restart() {
    engineRef.current?.stop()
    engineRef.current = null
    setResult(null)
    setPhase('welcome')
  }

  return (
    <View style={{ flex: 1, backgroundColor: C.bg }}>
      <StatusBar style="light" />

      {error && phase === 'welcome' && (
        <View style={s.errBox}><Text style={s.errText}>{error}</Text></View>
      )}

      {phase === 'welcome' && !cfg && !error && (
        <View style={s.center}>
          <ActivityIndicator color={C.accent} size="large" />
          <Text style={s.loadingText}>Connecting to backend…</Text>
        </View>
      )}

      {phase === 'welcome' && (cfg || error) && (
        <Welcome mlLoaded={mlLoaded} onStart={handleStart} />
      )}

      {phase === 'session' && engineRef.current && cfg && (
        <Session
          engine={engineRef.current}
          cfg={cfg}
          useCamera={opts.useCamera}
          adhd={opts.adhd}
          hasCamPermission={!!camPerm?.granted}
          onComplete={handleComplete}
        />
      )}

      {phase === 'results' && result && <Results result={result} onRestart={restart} />}
    </View>
  )
}

const s = StyleSheet.create({
  center: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  loadingText: { color: C.muted, marginTop: 14 },
  errBox: { position: 'absolute', top: 54, left: 16, right: 16, zIndex: 10, backgroundColor: C.panel, borderColor: C.red, borderWidth: 1, borderRadius: 12, padding: 14 },
  errText: { color: C.red, fontSize: 13, lineHeight: 19 },
})
