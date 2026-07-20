// Real webcam eye tracking with MediaPipe FaceLandmarker (478 landmarks + iris).
// Port of src/gaze/tracker.py: normalise each iris inside its eye box, average
// both eyes, mirror x, apply calibration, then exponential smoothing.
import { FaceLandmarker, FilesetResolver } from '@mediapipe/tasks-vision'
import { Calibrator } from './calibrator.js'

// Loaded from CDN on first use (WASM runtime + model). Needs internet once;
// the browser caches them afterwards.
const WASM_URL =
  'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm'
const MODEL_URL =
  'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task'

// eye-box landmark indices (same as tracker.py)
const L = { OUTER: 33, INNER: 133, TOP: 159, BOTTOM: 145 }
const R = { INNER: 362, OUTER: 263, TOP: 386, BOTTOM: 374 }

function irisCenter(lm, start) {
  let x = 0, y = 0
  for (let i = start; i < start + 5; i++) {
    x += lm[i].x
    y += lm[i].y
  }
  return [x / 5, y / 5]
}

export class GazeEngine {
  constructor(alpha = 0.6) {
    this.mode = 'live'
    this.landmarker = null
    this.video = null
    this.running = false
    this.alpha = alpha
    this.sx = null
    this.sy = null
    this.calibrator = new Calibrator()
    this.latest = null // { t, x, y, confidence }
    this.rawLatest = null // { rx, ry, confidence } pre-calibration
    this.faceVisible = false
    this._lastVideoTime = -1
  }

  async init() {
    const fileset = await FilesetResolver.forVisionTasks(WASM_URL)
    this.landmarker = await FaceLandmarker.createFromOptions(fileset, {
      baseOptions: { modelAssetPath: MODEL_URL, delegate: 'GPU' },
      runningMode: 'VIDEO',
      numFaces: 1,
    })
  }

  async startCamera() {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { width: 640, height: 480, facingMode: 'user' },
      audio: false,
    })
    const video = document.createElement('video')
    video.srcObject = stream
    video.playsInline = true
    video.muted = true
    await video.play()
    this.video = video
    this.stream = stream
    this.running = true
    this._loop()
    return video
  }

  stop() {
    this.running = false
    if (this.stream) this.stream.getTracks().forEach((t) => t.stop())
  }

  setCalibration(calibrator) {
    this.calibrator = calibrator
    this.sx = null
    this.sy = null
  }

  _loop() {
    if (!this.running) return
    const video = this.video
    if (video && video.currentTime !== this._lastVideoTime && video.readyState >= 2) {
      this._lastVideoTime = video.currentTime
      const now = performance.now()
      const res = this.landmarker.detectForVideo(video, now)
      if (res.faceLandmarks && res.faceLandmarks.length > 0) {
        this._process(res.faceLandmarks[0])
      } else {
        this.faceVisible = false
      }
    }
    requestAnimationFrame(() => this._loop())
  }

  _process(lm) {
    this.faceVisible = true
    const [lix, liy] = irisCenter(lm, 468)
    const [rix, riy] = irisCenter(lm, 473)

    // left eye box
    const lOuter = lm[L.OUTER].x, lInner = lm[L.INNER].x
    const lTop = lm[L.TOP].y, lBot = lm[L.BOTTOM].y
    const ew_l = Math.abs(lInner - lOuter), eh_l = Math.abs(lBot - lTop)
    if (ew_l < 1e-4 || eh_l < 1e-4) return
    const nlx = (lix - lOuter) / ew_l
    const nly = (liy - lTop) / eh_l

    // right eye box
    const rInner = lm[R.INNER].x, rOuter = lm[R.OUTER].x
    const rTop = lm[R.TOP].y, rBot = lm[R.BOTTOM].y
    const ew_r = Math.abs(rInner - rOuter), eh_r = Math.abs(rBot - rTop)
    if (ew_r < 1e-4 || eh_r < 1e-4) return
    const nrx = (rix - rOuter) / ew_r
    const nry = (riy - rTop) / eh_r

    let rawX = (nlx + nrx) / 2
    let rawY = (nly + nry) / 2
    rawX = 1.0 - rawX // mirror x

    // eye openness -> confidence (drops on blinks)
    const openL = eh_l / (ew_l + 1e-6)
    const openR = eh_r / (ew_r + 1e-6)
    const confidence = Math.min(1, Math.max(0, Math.min(openL, openR) / 0.3))

    this.rawLatest = { rx: rawX, ry: rawY, confidence }

    let [x, y] = this.calibrator.transform(rawX, rawY)
    if (this.sx === null) {
      this.sx = x
      this.sy = y
    } else {
      this.sx = this.alpha * this.sx + (1 - this.alpha) * x
      this.sy = this.alpha * this.sy + (1 - this.alpha) * y
    }
    this.latest = {
      t: performance.now() / 1000,
      x: Math.min(1, Math.max(0, this.sx)),
      y: Math.min(1, Math.max(0, this.sy)),
      confidence,
    }
  }

  getLatest() {
    return this.latest
  }

  getRaw() {
    return this.rawLatest
  }
}
