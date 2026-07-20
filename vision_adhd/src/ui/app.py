import time
import random
import numpy as np
import pygame

from src.gaze.tracker import GazePoint
from src.gaze.calibration import Calibration
from src.gaze.recorder import GazeRecorder
from src.tasks.fixation import FixationTask
from src.tasks.prosaccade import ProsaccadeTask
from src.tasks.antisaccade import AntisaccadeTask
from src.tasks.pursuit import SmoothPursuitTask
from src.tasks.distractor import DistractorTask
from src.features.extractor import FeatureExtractor
from src.models.classifier import AttentionClassifier
from src.ui.screens import draw_welcome, draw_instructions, draw_results


class DemoGazeTracker:
    """Fake tracker that returns simulated GazePoints - no webcam needed."""

    def __init__(self, cfg, adhd_mode=False):
        self.cfg = cfg
        self.adhd_mode = adhd_mode
        self.calibration = None
        self._x = 0.5
        self._y = 0.5

    def start(self):
        print("DemoGazeTracker started (no webcam)")
        return True

    def stop(self):
        print("DemoGazeTracker stopped")

    def get_frame(self):
        return np.zeros((10, 10, 3), dtype=np.uint8)

    def process_frame(self, frame):
        return self.get_gaze_point()

    def get_gaze_point(self):
        # random walk - adhd_mode makes movements bigger/noisier
        noise = 0.08 if self.adhd_mode else 0.02
        self._x = float(np.clip(self._x + random.uniform(-noise, noise), 0.0, 1.0))
        self._y = float(np.clip(self._y + random.uniform(-noise, noise), 0.0, 1.0))

        return GazePoint(
            timestamp=time.time(),
            screen_x=self._x,
            screen_y=self._y,
            raw_left_iris=(self._x, self._y),
            raw_right_iris=(self._x, self._y),
            confidence=1.0
        )

    def set_calibration(self, calibration):
        self.calibration = calibration

    def reset_smoothing(self):
        pass

class NeuroGazeApp:
    """Main controller - runs the full screening flow start to finish."""

    def __init__(self, cfg, demo=False, adhd_mode=False, auto=False):
        self.cfg = cfg
        self.demo = demo
        self.adhd_mode = adhd_mode
        # auto = headless run: skip the SPACE prompts and auto-export the PDF.
        # Intended for demo/testing without a person at the keyboard.
        self.auto = auto
        self.screen = None
        self.tracker = None
        self.recorder = None

    def run(self):
        pygame.init()
        W, H = self.cfg['app']['window_width'], self.cfg['app']['window_height']
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption(self.cfg['app']['title'])

        # pick real or fake tracker
        if self.demo:
            self.tracker = DemoGazeTracker(self.cfg, adhd_mode=self.adhd_mode)
        else:
            from src.gaze.tracker import GazeTracker
            self.tracker = GazeTracker(self.cfg)

        if not self.tracker.start():
            print("Could not start tracker")
            return

        self.recorder = GazeRecorder(self.tracker, self.cfg)

        # 1. welcome
        draw_welcome(self.screen, self.cfg)
        pygame.display.flip()
        self._wait_for_space()

        # 2. calibration
        calibration = Calibration(self.cfg)
        calibration.run(self.screen, self.tracker)
        self.tracker.set_calibration(calibration)

        # 3. run all 5 tasks
        task_classes = {
            "fixation": (FixationTask, "Stare at the dot in the center."),
            "prosaccade": (ProsaccadeTask, "Look toward the target as soon as it appears."),
            "antisaccade": (AntisaccadeTask, "Look AWAY from the target, opposite side."),
            "pursuit": (SmoothPursuitTask, "Follow the moving dot with your eyes."),
            "distractor": (DistractorTask, "Focus on the RED circle, ignore blue ones."),
        }

        task_results = {}
        for task_name, (TaskClass, instructions) in task_classes.items():
            draw_instructions(self.screen, task_name.title(), instructions)
            pygame.display.flip()
            self._wait_for_space()

            task = TaskClass(self.cfg, self.screen, self.recorder)
            task_results[task_name] = task.run()

        # 4. feature extraction
        extractor = FeatureExtractor()
        features = extractor.compute(task_results)

        # 5. classification
        classifier = AttentionClassifier(self.cfg)
        risk_score = classifier.classify(features)

        # 6. results screen
        draw_results(self.screen, risk_score)
        pygame.display.flip()
        self._wait_for_results_key(risk_score)

        # 7. save session
        self._save_session(task_results, features, risk_score)
        self._cleanup()

    def _wait_for_space(self):
        """Block until user presses SPACE or closes the window."""
        if self.auto:
            pygame.event.pump()   # keep the window responsive, then continue
            return
        waiting = True
        while waiting:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self._cleanup()
                    exit()
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    waiting = False
    
    def _wait_for_results_key(self, risk_score):
        """On results screen: SPACE to continue, P to export PDF."""
        from src.ui.report import export_pdf
        import os

        if self.auto:
            os.makedirs("data/sessions", exist_ok=True)
            session_id = time.strftime("%Y%m%d_%H%M%S")
            export_pdf(risk_score, session_id, f"data/sessions/{session_id}_report.pdf")
            return

        waiting = True
        while waiting:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self._cleanup()
                    exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        waiting = False
                    if event.key == pygame.K_p:
                        os.makedirs("data/sessions", exist_ok=True)
                        session_id = time.strftime("%Y%m%d_%H%M%S")
                        pdf_path = f"data/sessions/{session_id}_report.pdf"
                        export_pdf(risk_score, session_id, pdf_path)

    def _save_session(self, task_results, features, risk_score):
        import json, os
        session_id = time.strftime("%Y%m%d_%H%M%S")
        os.makedirs("data/sessions", exist_ok=True)

        session_data = {
            "session_id": session_id,
            "features": {
                "fixation_drift_rms": features.fixation_drift_rms,
                "gaze_dispersion": features.gaze_dispersion,
                "inhibitory_error_rate": features.inhibitory_error_rate,
                "prosaccade_latency_cv": features.prosaccade_latency_cv,
                "rtv_score": features.rtv_score,
                "distractor_ratio": features.distractor_ratio,
                "tracking_error_rms": features.tracking_error_rms,
            },
            "risk_score": {
                "composite_score": risk_score.composite_score,
                "category": risk_score.category,
                "model_used": risk_score.model_used,
            }
        }

        path = f"data/sessions/{session_id}.json"
        with open(path, "w") as f:
            json.dump(session_data, f, indent=2)
        print(f"Session saved to {path}")

    def _cleanup(self):
        if self.tracker:
            self.tracker.stop()
        pygame.quit()