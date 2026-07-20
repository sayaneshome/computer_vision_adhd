import time
import pygame
from src.tasks.base import BaseTask, TaskResult, TrialResult
from src.gaze.recorder import GazeRecorder
import random

class AntisaccadeTask(BaseTask):
    """Anti-saccade task - user looks away from the jumping target."""
    def __init__(self, cfg, screen, recorder):
         super().__init__(cfg, screen, recorder)
         self.n_trials = cfg['tasks']['antisaccade']['n_trials']
         self.gap_duration_ms = cfg['tasks']['antisaccade']['gap_duration_ms']
         self.target_eccentricity_deg = cfg['tasks']['prosaccade']['target_eccentricity_deg']
         self.response_window_ms = cfg['tasks']['prosaccade']['response_window_ms']

         W, H = self.get_screen_size()
         self.target_px = int(self.target_eccentricity_deg * (W / 60))

    def run(self):
         #start recording
         self.recorder.start_recording("antisaccade")

         #get centre
         W, H = self.get_screen_size()
         cx = W // 2
         cy = H // 2

         task_start = time.time()
         trials = []

         for trial_index in range(self.n_trials):
              #cross
              self.screen.fill((0,0,0))
              self.draw_fixation_cross(cx,cy)
              pygame.display.flip()
              self.wait_ms(self.gap_duration_ms)

              #on random side and log
              side = random.choice([-1,1])
              target_x = cx + (side * self.target_px)
              self.recorder.log_event("stimulus_onset",
                                      position=(target_x/W, cy/H),
                                      side=side)
              
              #target dot
              self.screen.fill((0,0,0))
              pygame.draw.circle(self.screen, (255,0,0), (target_x, cy), 15)
              pygame.display.flip()
              stimulus_time = time.time()

              # watch for response within response window
              response_time = None
              correct = False

              while (time.time() - stimulus_time) * 1000 < self.response_window_ms:
                  gaze = self.recorder.get_latest()
                  if gaze:
                    # normalize gaze x to center (0.5 = center)
                    gaze_x = gaze.screen_x - 0.5
                     # check if eyes moved to correct side
                    if side == 1 and gaze_x < -0.1:    # target was right, eyes went left
                        response_time = time.time() - stimulus_time
                        correct = True
                        break
                    elif side == -1 and gaze_x > 0.1:  # target was left, eyes went right
                         response_time = time.time() - stimulus_time
                         correct = True
                         break
                    
              #save trial result
              trials.append(TrialResult(
               trial_index = trial_index,
               stimulus_pos = (target_x/W,cy/H),
               response_time= response_time,
               correct = correct,
               extra={"side":side} 
                 ))
              
              #blank screen
              self.screen.fill((0,0,0))
              pygame.display.flip()
              self.wait_ms(500)
              
         
         #stop recording
         data = self.recorder.stop_recording()

         #return taskresult
         return TaskResult(
            task_name = "antisaccade",
            trials = trials,
            gaze_data = data,
            duration_s = time.time() - task_start,
            completed = True
         )
              
         
            





