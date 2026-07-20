// Simulated gaze engine for mobile. On-device iris tracking needs native
// modules beyond a prototype's scope, so the mobile app estimates gaze as a
// stimulus-driven random walk (the same model the desktop demo uses). The
// front camera is shown for engagement/framing. Toggle ADHD mode to see how
// noisier, less attentive gaze changes the biomarkers.
export class DemoEngine {
  constructor(adhdMode = false) {
    this.mode = 'demo'
    this.adhdMode = adhdMode
    this.x = 0.5
    this.y = 0.5
    this.target = null
    this.running = true
    this.latest = { t: 0, x: 0.5, y: 0.5, confidence: 1 }
    this._tick()
  }

  setTarget(t) { this.target = t }
  stop() { this.running = false }

  _tick() {
    if (!this.running) return
    const noise = this.adhdMode ? 0.08 : 0.02
    if (this.target) {
      const pull = this.adhdMode ? 0.06 : 0.18
      this.x += (this.target.x - this.x) * pull
      this.y += (this.target.y - this.y) * pull
    }
    this.x = Math.min(1, Math.max(0, this.x + (Math.random() * 2 - 1) * noise))
    this.y = Math.min(1, Math.max(0, this.y + (Math.random() * 2 - 1) * noise))
    this.latest = { t: Date.now() / 1000, x: this.x, y: this.y, confidence: 1 }
    setTimeout(() => this._tick(), 1000 / 30)
  }

  getLatest() { return this.latest }
}
