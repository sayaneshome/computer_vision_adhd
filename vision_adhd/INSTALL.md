# NeuroGaze — Install & Run Guide

Hi! This guide gets **NeuroGaze** (a webcam attention-screening app) running on your
computer from scratch. No prior setup of this project is assumed. It takes ~10 minutes.

There are three parts, but you only need the first two to use the app:

1. **Backend** — a small Python server that does the scoring.
2. **Web app** — what you open in your browser.
3. **Mobile app** *(optional)* — an Expo/React-Native app for phones.

---

## 1. Install the prerequisites (once)

You need two things installed on your machine:

| Tool | Version | Get it from |
|------|---------|-------------|
| **Python** | 3.10 or newer | https://www.python.org/downloads/ |
| **Node.js** | 18 or newer | https://nodejs.org (choose the LTS version) |

Check they're installed — open a terminal (macOS: *Terminal*; Windows: *PowerShell*) and run:

```bash
python3 --version    # Windows: python --version
node --version
```

Both should print a version number. If not, install the missing one and reopen the terminal.

---

## 2. Get the code

Unzip the package you received (`neurogaze.zip`) to a folder you like, e.g. your Desktop.
Then `cd` into it in your terminal:

```bash
cd path/to/neurogaze
```

---

## 3. Run it — the easy way (macOS / Linux)

```bash
./setup.sh      # installs everything (first time only, ~5 min)
./run_dev.sh    # starts the backend + web app
```

Then open **http://localhost:5173** in your browser. Done! Jump to
[How to use it](#5-how-to-use-it).

> If you get `permission denied`, run `chmod +x setup.sh run_dev.sh` once, then retry.

---

## 4. Run it — manual steps (works on Windows too)

Do this if you're on Windows, or if the scripts above didn't work. You'll use **two
terminal windows** — one for the backend, one for the web app.

### Terminal 1 — Backend

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --port 8000
```

**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
uvicorn backend.main:app --port 8000
```

✅ You should see `Uvicorn running on http://127.0.0.1:8000`.
Test it by opening http://localhost:8000/api/health — it should show
`{"status":"ok","ml_loaded":true}`. **Leave this terminal running.**

### Terminal 2 — Web app

```bash
cd web
npm install          # first time only
npm run dev
```

✅ You should see `Local: http://localhost:5173/`. Open that URL in your browser.

---

## 5. How to use it

On the welcome screen pick a mode:

- **🧪 Demo (simulated)** — *start here.* No camera needed. It runs the whole 5-task
  session with a simulated eye (a blue dot you'll see moving on screen) and shows you a
  score. Leave **Auto-run** checked and it plays through hands-free. Toggle
  **"Simulate ADHD-like gaze"** and run again to see how the score changes.
- **🎥 Live webcam** — real eye tracking with your webcam. Your browser will ask for
  camera permission (click **Allow**). You'll do a quick 9-point calibration (look at
  each dot), then the 5 tasks run. Best in a well-lit room with your face centered.

At the end you get a **score (0–100)**, a **biomarker breakdown**, and a
**Download PDF report** button. **History** (top-right) lists your past sessions.

---

## 6. Mobile app (optional)

The phone app needs the backend (Part 1) running on your computer first.

```bash
cd mobile
npm install
npx expo start
```

Install **Expo Go** on your phone (App Store / Play Store) and scan the QR code shown in
the terminal.

⚠️ **Important:** a phone can't reach your computer's `localhost`. Find your computer's
local IP address (macOS: *System Settings → Wi-Fi → Details*; Windows: run `ipconfig`),
then open `mobile/app.json` and set it under `extra`:

```json
"extra": { "apiUrl": "http://192.168.1.23:8000" }
```

(use your actual IP). Save, and restart `npx expo start`. Your phone and computer must be
on the **same Wi-Fi network**.

---

## 7. Troubleshooting

| Problem | Fix |
|--------|-----|
| **Web app says "Backend unavailable"** | The backend (Terminal 1) isn't running, or not on port 8000. Start it and check http://localhost:8000/api/health. |
| **`Port 8000 already in use`** | Something else is using it. Start the backend on another port: `uvicorn backend.main:app --port 8010`, and start the web app with `VITE_API_TARGET=http://localhost:8010 npm run dev`. |
| **`Port 5173 in use`** | Vite will offer another port automatically — use the URL it prints. |
| **Live mode: "no face detected" / stuck** | Improve lighting, center your face, remove backlight. Or just use Demo mode. |
| **Live mode won't load / spins forever** | Live mode downloads the face-tracking model from the internet **the first time** — make sure you're online. It's cached afterward. |
| **Camera permission was denied** | Allow camera for `localhost` in your browser's site settings, then reload. |
| **Windows: `Activate.ps1 cannot be loaded`** | Run PowerShell as Administrator once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then retry. Or use `venv\Scripts\activate.bat` in Command Prompt. |
| **`npm install` fails** | Make sure Node is 18+ (`node --version`). Delete `web/node_modules` and try again. |

---

## 8. Please remember

NeuroGaze is a **research/education prototype**, **not a medical device and not a
diagnosis**. The scoring model was trained on a very small dataset, so the numbers are
**illustrative only**. For any real concern about attention or ADHD, consult a licensed
clinician. (More detail in `NOTES_ML.md` and `README.md`.)

Questions? Everything technical is in `README.md`.
