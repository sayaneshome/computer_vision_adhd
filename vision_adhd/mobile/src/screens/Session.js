import React, { useEffect, useRef, useState } from 'react'
import { View, Text, TouchableOpacity, StyleSheet, Dimensions } from 'react-native'
import { CameraView } from 'expo-camera'
import { C } from '../theme'
import { Stage, TASK_LIST, runTask } from '../tasks'

export default function Session({ engine, cfg, useCamera, adhd, hasCamPermission, onComplete }) {
  const [dims, setDims] = useState(Dimensions.get('window'))
  const [taskIdx, setTaskIdx] = useState(0)
  const [phase, setPhase] = useState('instr') // instr | running | scoring
  const [status, setStatus] = useState('')
  const [scene, setScene] = useState({ cross: false, dot: null, distractors: [] })
  const [cursor, setCursor] = useState({ x: 0.5, y: 0.5 })
  const resultsRef = useRef({})

  const W = dims.width
  const H = dims.height

  useEffect(() => {
    const sub = Dimensions.addEventListener('change', ({ window }) => setDims(window))
    return () => sub?.remove?.()
  }, [])

  // gaze cursor updater
  useEffect(() => {
    const iv = setInterval(() => {
      const g = engine.getLatest()
      if (g) setCursor({ x: g.x, y: g.y })
    }, 1000 / 30)
    return () => clearInterval(iv)
  }, [engine])

  async function begin() {
    setPhase('running')
    const task = TASK_LIST[taskIdx]
    const stage = new Stage(engine, setScene)
    const result = await runTask(task.name, stage, cfg, setStatus)
    resultsRef.current[task.name] = result
    setScene({ cross: false, dot: null, distractors: [] })

    if (taskIdx + 1 < TASK_LIST.length) {
      setTaskIdx(taskIdx + 1)
      setPhase('instr')
    } else {
      setPhase('scoring')
      onComplete({
        mode: 'demo',
        adhd_mode: !!adhd,
        platform: 'mobile',
        tasks: resultsRef.current,
      })
    }
  }

  const task = TASK_LIST[taskIdx]

  return (
    <View style={s.root}>
      {/* stimuli */}
      {scene.cross && (
        <>
          <View style={[s.crossH, { left: W / 2 - 16, top: H / 2 - 1 }]} />
          <View style={[s.crossV, { left: W / 2 - 1, top: H / 2 - 16 }]} />
        </>
      )}
      {scene.dot && (
        <View style={[s.dot, { backgroundColor: scene.dot.color, left: scene.dot.x * W - 15, top: scene.dot.y * H - 15 }]} />
      )}
      {scene.distractors.map((d, i) => (
        <View key={i} style={[s.dot, { backgroundColor: '#3f7bff', left: d.x * W - 15, top: d.y * H - 15 }]} />
      ))}

      {/* gaze cursor */}
      <View style={[s.cursor, { left: cursor.x * W - 13, top: cursor.y * H - 13 }]} pointerEvents="none" />

      {/* camera PIP */}
      {useCamera && hasCamPermission && (
        <View style={s.pip}>
          <CameraView style={{ flex: 1 }} facing="front" />
        </View>
      )}

      {phase === 'running' && (
        <View style={s.hud}><Text style={s.hudText}>{status}</Text></View>
      )}

      {phase === 'instr' && (
        <View style={s.overlay}>
          <View style={s.dots}>
            {TASK_LIST.map((t, i) => (
              <View key={t.name} style={[s.stepDot, i < taskIdx && s.stepDone, i === taskIdx && s.stepCur]} />
            ))}
          </View>
          <Text style={s.taskTitle}>{task.label}</Text>
          <Text style={s.taskInstr}>{task.instr}</Text>
          <Text style={s.taskCount}>Task {taskIdx + 1} of {TASK_LIST.length}</Text>
          <TouchableOpacity style={s.btn} onPress={begin}>
            <Text style={s.btnText}>Begin {task.label} →</Text>
          </TouchableOpacity>
        </View>
      )}

      {phase === 'scoring' && (
        <View style={s.overlay}>
          <Text style={s.taskInstr}>Scoring your session…</Text>
        </View>
      )}
    </View>
  )
}

const s = StyleSheet.create({
  root: { flex: 1, backgroundColor: '#000' },
  crossH: { position: 'absolute', width: 32, height: 2, backgroundColor: '#fff' },
  crossV: { position: 'absolute', width: 2, height: 32, backgroundColor: '#fff' },
  dot: { position: 'absolute', width: 30, height: 30, borderRadius: 15 },
  cursor: { position: 'absolute', width: 26, height: 26, borderRadius: 13, borderWidth: 2, borderColor: 'rgba(91,140,255,0.9)', backgroundColor: 'rgba(91,140,255,0.3)' },
  pip: { position: 'absolute', right: 14, bottom: 40, width: 90, height: 120, borderRadius: 12, overflow: 'hidden', borderColor: C.line, borderWidth: 1 },
  hud: { position: 'absolute', top: 54, left: 0, right: 0, alignItems: 'center' },
  hudText: { color: C.ink, backgroundColor: 'rgba(0,0,0,0.6)', paddingHorizontal: 14, paddingVertical: 6, borderRadius: 999, fontSize: 13, overflow: 'hidden' },
  overlay: { position: 'absolute', inset: 0, top: 0, left: 0, right: 0, bottom: 0, backgroundColor: 'rgba(3,6,14,0.94)', alignItems: 'center', justifyContent: 'center', padding: 28 },
  dots: { flexDirection: 'row', gap: 6, marginBottom: 20 },
  stepDot: { width: 8, height: 8, borderRadius: 4, backgroundColor: C.line },
  stepDone: { backgroundColor: C.green },
  stepCur: { backgroundColor: C.accent },
  taskTitle: { color: C.ink, fontSize: 26, fontWeight: '800', marginBottom: 10 },
  taskInstr: { color: C.muted, fontSize: 16, lineHeight: 24, textAlign: 'center' },
  taskCount: { color: C.muted, opacity: 0.7, fontSize: 13, marginTop: 14 },
  btn: { backgroundColor: C.accent, borderRadius: 12, paddingVertical: 14, paddingHorizontal: 26, marginTop: 22 },
  btnText: { color: '#fff', fontSize: 16, fontWeight: '700' },
})
