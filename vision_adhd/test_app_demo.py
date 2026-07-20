"""Headless end-to-end smoke test: runs the full demo flow (calibration + all 5
tasks + feature extraction + classification + session/PDF export) with simulated
gaze and no keyboard input. Uses the shrunk config_fast.yaml so it finishes fast.

Run:  SDL_VIDEODRIVER=dummy python test_app_demo.py
"""
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import yaml
from src.ui.app import NeuroGazeApp

CFG = "config_fast.yaml" if os.path.exists("config_fast.yaml") else "config.yaml"
with open(CFG) as f:
    cfg = yaml.safe_load(f)

# demo=True -> simulated gaze (no webcam); auto=True -> no SPACE prompts, auto PDF
app = NeuroGazeApp(cfg, demo=True, adhd_mode=True, auto=True)
app.run()
print("Headless demo run complete!")
