import yaml
import time
from src.gaze.tracker import GazeTracker

with open('config.yaml') as f:
    cfg = yaml.safe_load(f)

tracker = GazeTracker(cfg)

if not tracker.start():
    print("Camera failed!")
    exit()

print("Move your eyes around! Press Ctrl+C to stop.")

try:
    while True:
        gaze = tracker.get_gaze_point()
        if gaze:
            print(f"x={gaze.screen_x:.3f}  y={gaze.screen_y:.3f}  yaw={gaze.head_yaw:.2f}  pitch={gaze.head_pitch:.2f}")
        else:
            print("No face detected...")
        time.sleep(0.1)

except KeyboardInterrupt:
    print("Stopped!")

finally:
    tracker.stop()

