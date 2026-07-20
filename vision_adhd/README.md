# Vision_ADHD

Webcam-based **attention / ADHD screening**. A five-task eye-tracking session extracts
seven attention biomarkers and combines them into a single screening score with an ML
ensemble (SVM + Random Forest) and a rule-based fallback.

> 🚀 **New here / just want to run it?** See **[INSTALL.md](INSTALL.md)** for a
> step-by-step, from-scratch setup guide (macOS, Linux, and Windows).

This repo ships **three front-ends over one scoring pipeline**:

| Component | Stack | Eye tracking |
|---|---|---|
| **Backend API** | FastAPI (wraps the original `src/` pipeline) | — |
| **Web app** (`web/`) | React + Vite | **Real** in-browser iris tracking (MediaPipe FaceLandmarker) |
| **Mobile app** (`mobile/`) | Expo / React Native | Front camera + simplified on-device gaze model |
| **Desktop CLI** (`main.py`) | pygame | Real webcam (OpenCV + MediaPipe) — the original app |

The **7-biomarker contract is shared** end-to-end (`src/data/loader.py::BIOMARKER_NAMES`
= `FeatureVector.to_array()` order), so every front-end is scored by exactly the same
Python code.

```
┌────────── web (React + MediaPipe) ──────────┐
│  runs 5 tasks → collects gaze + trials      │
└──────────────────────┬──────────────────────┘
┌──── mobile (Expo) ────┤   POST /api/score (raw task data as JSON)
│  runs 5 tasks         │            │
└───────────────────────┘            ▼
                        ┌──────── FastAPI backend ────────┐
                        │ adapters → FeatureExtractor →   │
                        │ AttentionClassifier → RiskScore │
                        │ SQLite sessions + PDF report    │
                        └─────────────────────────────────┘
```

---

## Quick start (backend + web)

```bash
./run_dev.sh
```

This creates the venv, installs deps, starts the API on **:8000** and the web app on
**:5173**. Open http://localhost:5173 and pick **Demo** (no camera) or **Live webcam**.

### Manual

**1. Backend**
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```
Sanity check: `curl localhost:8000/api/health` → `{"status":"ok","ml_loaded":true}`
Interactive docs: http://localhost:8000/docs

**2. Web app**
```bash
cd web
npm install
npm run dev            # http://localhost:5173  (proxies /api → :8000)
```
- **Live mode** requires a webcam and loads the MediaPipe model from CDN on first run
  (needs internet once; then cached). Runs a 9-point calibration before the tasks.
- **Demo mode** needs no camera and works fully offline.

**3. Mobile app (Expo)**
```bash
cd mobile
npm install
# A phone can't reach "localhost" — set your computer's LAN IP in app.json:
#   "extra": { "apiUrl": "http://192.168.x.x:8000" }
npx expo start        # scan the QR with Expo Go (iOS/Android)
```

---

## API

| Method | Path | Purpose |
|---|---|---|
| `GET`  | `/api/health` | status + whether the ML models loaded |
| `GET`  | `/api/config` | task params, risk thresholds, normative stats, biomarker list |
| `POST` | `/api/score` | score a full session (raw task data) → `RiskScore` (+ saves it) |
| `POST` | `/api/demo/{control\|adhd}` | generate + score a simulated session (testing / mobile fallback) |
| `GET`  | `/api/sessions` | list stored sessions |
| `GET`  | `/api/sessions/{id}` | one session's full detail |
| `GET`  | `/api/sessions/{id}/report.pdf` | 1-page PDF report |

**Scoring payload** (`POST /api/score`): each of the five tasks contributes a gaze
stream, task events, and trial outcomes. Missing tasks are scored as NaN biomarkers.

```jsonc
{
  "mode": "live",            // or "demo"
  "platform": "web",         // or "mobile"
  "tasks": {
    "fixation":    { "gaze": [{"t":0.0,"x":0.5,"y":0.5}, …] },
    "prosaccade":  { "trials": [{"response_time":0.28,"correct":true}, …] },
    "antisaccade": { "trials": [{"correct":false,"response_time":null}, …] },
    "pursuit":     { "gaze": [ … ], "events": [{"type":"target_pos","t":0.1,"position":[0.7,0.5]}, …] },
    "distractor":  { "trials": [{"extra":{"distractor_ratio":0.2}}, …] }
  }
}
```

The backend never re-implements the science: `backend/adapters.py` wraps this JSON in
duck-typed objects and hands them to the **unmodified** `FeatureExtractor` /
`AttentionClassifier`.

---

## The 7 biomarkers

`fixation_drift_rms`, `gaze_dispersion`, `inhibitory_error_rate`,
`prosaccade_latency_cv`, `rtv_score`, `distractor_ratio`, `tracking_error_rms`.

## Important limitations (read `NOTES_ML.md`)

- **Not a diagnosis / not a medical device.** Screening prototype only.
- The bundled ML models were trained on a **tiny, imbalanced** public dataset
  (n≈30) with a **train/serve gap** (5 of 7 biomarkers are proxies at train time). On
  this data the ensemble does **not** reliably beat the rule-based baseline. Scores are
  **illustrative**. Retrain with a task-structured dataset to make ML meaningful.
- Web live-mode gaze accuracy depends on lighting, calibration, and head stability.
- Mobile gaze is a **simplified prototype model** (no native iris tracking); the front
  camera is shown for framing/engagement.

## Repo layout

```
backend/      FastAPI app (main, schemas, adapters, store, demo generator)
web/          React + Vite web app (MediaPipe eye tracking)
mobile/       Expo React Native app
src/          Original screening pipeline (tasks, features, models, gaze)  ← unchanged
main.py       Original desktop CLI (screen / demo / train / analyze)
data/         models/, raw datasets, sessions, neurogaze.db (SQLite)
```
