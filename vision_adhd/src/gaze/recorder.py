import threading
import time
from src.gaze.tracker import GazeData, GazePoint

class GazeRecorder:
     """Records gaze points in a background thread at 30Hz during tasks."""
     def __init__ (self, tracker, config: dict) :
        #store the tracker
        self.tracker = tracker
        self.cfg = config

        #recording state
        self._active_data = None
        self._latest_gaze = None
        self._recording = False
        self._thread = None
        self._lock = threading.Lock()
        
     def start_recording(self, task_name: str):
            #start recording gaze into new object
            with self._lock:
                self._active_data = GazeData(task_name = task_name)
                self._recording = True

            #start background thread
            self._thread = threading.Thread(
                target = self._record_loop,
                daemon = True
            )
            self._thread.start()
            print(f"Recording started for task: {task_name}")

     def stop_recording(self):
            #stop
            with self._lock:
                self._recording = False

            #wait
            if self._thread:
                self._thread.join(timeout=1.0)

            #get data and clear active data
            with self._lock:
                data = self._active_data
                self._active_data = None

            if data is None:
                from src.gaze.tracker import GazeData
                return GazeData(task_name="unknown")

            print(f"Recording stopped. Collected {len(data.points)} points")
            return data

     def get_latest(self):
            """Return the most recent GazePoint captured by the recorder thread."""
            with self._lock:
                return self._latest_gaze

     def log_event(self, event_type:str, **kwargs):
            #log a task event to active recording
            with self._lock:
                if self._recording and self._active_data:
                    self._active_data.log_event(event_type, **kwargs)

     def _record_loop(self):
            #records gaze at 30Hz
            target_interval = 1.0/30.0

            while True:
                with self._lock:
                    if not self._recording:
                        break

                loop_start = time.time()

                #get gaze point
                gaze = self.tracker.get_gaze_point()

                #save if got
                if gaze:
                    with self._lock:
                        self._latest_gaze = gaze
                        if self._active_data and self._recording:
                            self._active_data.add_point(gaze)

                #sleep to maintain 30Hz
                elapsed = time.time() - loop_start
                sleep_time= target_interval - elapsed
                if sleep_time > 0:
                    time.sleep(sleep_time)


                    
