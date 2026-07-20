import yaml
import time
from src.gaze.tracker import GazeTracker
from src.gaze.recorder import GazeRecorder

#load config
with open('config.yaml') as f:
    cfg = yaml.safe_load(f)

#create tracker and recorder
tracker = GazeTracker(cfg)
recorder = GazeRecorder(tracker, cfg)

#start
if not tracker.start():
    print("Cameras Failed!")
    exit()

print("Recording for 5 seconds - move your eyes around")

#start recording
gaze_data = recorder.start_recording("test_task")

#log test event
recorder.log_event("test_start", massage="hello")

time.sleep(5)

data = recorder.stop_recording()

#check
print(f"Task: {data.task_name}")
print(f"Points collected: {len(data.points)}")
print(f"Events logged: {len(data.events)}")
print(f"X range: {data.screen_x.min():.3f} - {data.screen_x.max():.3f}")

tracker.stop()
                                     
