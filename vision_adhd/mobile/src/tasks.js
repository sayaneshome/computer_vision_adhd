// Mobile task runner — same five tasks and scoring contract as the web app,
// but stimuli are drawn as absolutely-positioned Views (via a `render` callback
// that pushes a scene object into React state) instead of onto a canvas.
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

const CENTER = 0.5
const ECC = 0.17
const THRESH = 0.1

export class Stage {
  constructor(engine, render) {
    this.engine = engine
    this.render = render // (scene) => void
    this._gaze = []
    this._events = []
    this._recording = false
    this._interval = null
    this._t0 = 0
  }

  scene(s) { this.render(s) }
  clear() { this.render({ cross: false, dot: null, distractors: [] }) }
  showCross() { this.render({ cross: true, dot: null, distractors: [] }) }
  showDot(x, y, color) { this.render({ cross: false, dot: { x, y, color }, distractors: [] }) }
  showTargetDistractors(target, distractors) {
    this.render({ cross: false, dot: { x: target.x, y: target.y, color: '#ff5470' }, distractors })
  }

  setStimulus(x, y) { if (this.engine.setTarget) this.engine.setTarget(x === null ? null : { x, y }) }
  gaze() { return this.engine.getLatest() }

  startRecording() {
    this._recording = true
    this._gaze = []
    this._events = []
    this._t0 = Date.now()
    this._interval = setInterval(() => {
      const g = this.engine.getLatest()
      if (g) this._gaze.push({ t: (Date.now() - this._t0) / 1000, x: g.x, y: g.y })
    }, 1000 / 30)
  }
  logEvent(type, extra = {}) {
    if (this._recording) this._events.push({ type, t: (Date.now() - this._t0) / 1000, ...extra })
  }
  stopRecording() {
    this._recording = false
    if (this._interval) clearInterval(this._interval)
    return { gaze: this._gaze, events: this._events }
  }
}

async function fixation(stage, cfg, onStatus) {
  const { n_blocks, block_duration_s } = cfg.tasks.fixation
  stage.startRecording()
  stage.setStimulus(CENTER, CENTER)
  for (let b = 0; b < n_blocks; b++) {
    onStatus(`Fixation block ${b + 1}/${n_blocks}`)
    stage.logEvent('fixation_onset', { block: b })
    stage.showDot(CENTER, CENTER, '#fff')
    await sleep(block_duration_s * 1000)
    stage.logEvent('fixation_offset', { block: b })
    stage.clear()
    await sleep(1000)
  }
  return { ...stage.stopRecording(), trials: [] }
}

async function saccade(stage, cfg, onStatus, { name, anti }) {
  const { n_trials, response_window_ms } = cfg.tasks.prosaccade
  const gap = anti ? cfg.tasks.antisaccade.gap_duration_ms : 500
  stage.startRecording()
  const trials = []
  for (let i = 0; i < n_trials; i++) {
    onStatus(`${name} ${i + 1}/${n_trials}`)
    stage.setStimulus(CENTER, CENTER)
    stage.showCross()
    await sleep(gap)
    const side = Math.random() < 0.5 ? -1 : 1
    const targetX = CENTER + side * ECC
    stage.logEvent('stimulus_onset', { position: [targetX, CENTER], side })
    const lookX = anti ? CENTER - side * ECC : targetX
    stage.setStimulus(lookX, CENTER)
    stage.showDot(targetX, CENTER, anti ? '#ff5470' : '#ffd23f')

    const start = Date.now()
    let rt = null
    let correct = false
    while (Date.now() - start < response_window_ms) {
      const g = stage.gaze()
      if (g) {
        const gx = g.x - CENTER
        if (anti) {
          if (side === 1 && gx < -THRESH) { rt = (Date.now() - start) / 1000; correct = true; break }
          if (side === -1 && gx > THRESH) { rt = (Date.now() - start) / 1000; correct = true; break }
        } else {
          if (side === 1 && gx > THRESH) { rt = (Date.now() - start) / 1000; break }
          if (side === -1 && gx < -THRESH) { rt = (Date.now() - start) / 1000; break }
        }
      }
      await sleep(12)
    }
    if (!anti) correct = rt !== null
    trials.push({ response_time: rt, correct, extra: { side } })
    stage.clear()
    await sleep(500)
  }
  return { ...stage.stopRecording(), trials }
}

async function pursuit(stage, cfg, onStatus) {
  const { duration_s } = cfg.tasks.pursuit
  const radius = 0.32
  stage.startRecording()
  onStatus('Follow the moving dot')
  const start = Date.now()
  await new Promise((resolve) => {
    const iv = setInterval(() => {
      const t = (Date.now() - start) / 1000
      if (t >= duration_s) { clearInterval(iv); return resolve() }
      const angle = (2 * Math.PI * t) / 5.0
      const tx = CENTER + radius * Math.cos(angle)
      const ty = CENTER + radius * Math.sin(angle)
      stage.setStimulus(tx, ty)
      stage.logEvent('target_pos', { position: [tx, ty] })
      stage.showDot(tx, ty, '#35c26b')
    }, 1000 / 30)
  })
  return { ...stage.stopRecording(), trials: [] }
}

async function distractor(stage, cfg, onStatus) {
  const { n_trials, n_distractors, display_duration_ms } = cfg.tasks.distractor
  const HIT = 0.08
  stage.startRecording()
  const trials = []
  for (let i = 0; i < n_trials; i++) {
    onStatus(`Distractor ${i + 1}/${n_trials}`)
    const target = { x: 0.15 + Math.random() * 0.7, y: 0.2 + Math.random() * 0.6 }
    const distractors = Array.from({ length: n_distractors }, () => ({
      x: 0.15 + Math.random() * 0.7,
      y: 0.2 + Math.random() * 0.6,
    }))
    stage.setStimulus(target.x, target.y)
    stage.showTargetDistractors(target, distractors)
    stage.logEvent('stimulus_onset', { target_pos: [target.x, target.y] })
    let onT = 0
    let onD = 0
    const start = Date.now()
    while (Date.now() - start < display_duration_ms) {
      const g = stage.gaze()
      if (g) {
        if (Math.hypot(g.x - target.x, g.y - target.y) < HIT) onT++
        for (const d of distractors) if (Math.hypot(g.x - d.x, g.y - d.y) < HIT) onD++
      }
      await sleep(16)
    }
    const total = onT + onD
    trials.push({
      response_time: null,
      correct: null,
      extra: { distractor_ratio: total > 0 ? onD / total : 0 },
    })
    stage.clear()
    await sleep(500)
  }
  return { ...stage.stopRecording(), trials }
}

export const TASK_LIST = [
  { name: 'fixation', label: 'Fixation', instr: 'Stare at the white dot in the center.' },
  { name: 'prosaccade', label: 'Pro-saccade', instr: 'Look TOWARD the yellow target when it appears.' },
  { name: 'antisaccade', label: 'Anti-saccade', instr: 'Look AWAY from the red target — opposite side.' },
  { name: 'pursuit', label: 'Smooth Pursuit', instr: 'Follow the moving green dot with your eyes.' },
  { name: 'distractor', label: 'Distractor', instr: 'Focus on the RED dot, ignore the blue ones.' },
]

export async function runTask(name, stage, cfg, onStatus) {
  if (name === 'fixation') return fixation(stage, cfg, onStatus)
  if (name === 'prosaccade') return saccade(stage, cfg, onStatus, { name: 'Pro-saccade', anti: false })
  if (name === 'antisaccade') return saccade(stage, cfg, onStatus, { name: 'Anti-saccade', anti: true })
  if (name === 'pursuit') return pursuit(stage, cfg, onStatus)
  if (name === 'distractor') return distractor(stage, cfg, onStatus)
  throw new Error('unknown task ' + name)
}
