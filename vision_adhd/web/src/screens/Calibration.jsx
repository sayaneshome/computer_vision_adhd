import React, { useEffect, useRef, useState } from 'react'
import { Calibrator } from '../gaze/calibrator.js'

const POINTS = []
for (const ty of [0.12, 0.5, 0.88]) for (const tx of [0.1, 0.5, 0.9]) POINTS.push({ tx, ty })

export default function Calibration({ engine, onDone }) {
  const [idx, setIdx] = useState(0)
  const [collecting, setCollecting] = useState(false)
  const samplesRef = useRef([])

  useEffect(() => {
    let cancelled = false
    async function runPoint() {
      // settle: let the eyes land on the target
      await new Promise((r) => setTimeout(r, 800))
      if (cancelled) return
      setCollecting(true)
      const acc = []
      const start = performance.now()
      while (performance.now() - start < 700) {
        const raw = engine.getRaw()
        if (raw && raw.confidence > 0.4) acc.push(raw)
        await new Promise((r) => setTimeout(r, 25))
      }
      if (cancelled) return
      if (acc.length > 0) {
        const rx = acc.reduce((a, s) => a + s.rx, 0) / acc.length
        const ry = acc.reduce((a, s) => a + s.ry, 0) / acc.length
        samplesRef.current.push({ rx, ry, tx: POINTS[idx].tx, ty: POINTS[idx].ty })
      }
      setCollecting(false)
      if (idx + 1 < POINTS.length) {
        setIdx(idx + 1)
      } else {
        const calib = new Calibrator()
        calib.fit(samplesRef.current)
        engine.setCalibration(calib)
        onDone(calib)
      }
    }
    runPoint()
    return () => { cancelled = true }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [idx])

  const p = POINTS[idx]
  return (
    <div className="calib-root">
      <div
        className="calib-target"
        style={{
          left: `${p.tx * 100}%`,
          top: `${p.ty * 100}%`,
          transform: collecting ? 'scale(0.7)' : 'scale(1)',
        }}
      />
      <div className="stage-hud" style={{ top: 24 }}>
        <span className="pill">
          Calibration — look at the dot &nbsp;·&nbsp; {idx + 1}/{POINTS.length}
        </span>
      </div>
    </div>
  )
}
