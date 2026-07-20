import time
import pygame
import math
import random
from src.tasks.base import BaseTask, TaskResult, TrialResult
from src.gaze.recorder import GazeRecorder

class DistractorTask(BaseTask):
    """Distractor task - user focuses on red target while ignoring blue distractor circles."""
    def __init__ (self, cfg, screen, recorder):
        super().__init__(cfg, screen, recorder)
        self.display_duration_ms = cfg['tasks']['distractor']['display_duration_ms']
        self.n_trials = cfg['tasks']['distractor']['n_trials']
        self.n_distractors = cfg['tasks']['distractor']['n_distractors']

    def run(self):
        # start recording
        self.recorder.start_recording("distractor")
    
        # get dimensions
        W, H = self.get_screen_size()
    
        task_start = time.time()
        trials = []

        for trial_index in range(self.n_trials):
            # random target position
            target_x = random.randint(50, W - 50)
            target_y = random.randint(50, H - 50)
    
            # random distractor positions
            distractors = []
            for _ in range(self.n_distractors):
                dx = random.randint(50, W - 50)
                dy = random.randint(50, H - 50)
                distractors.append((dx, dy))

            #draw
            self.screen.fill((0,0,0))
            pygame.draw.circle(self.screen, (255,0,0), (target_x,target_y), 15)
            for (dx, dy) in distractors:
                pygame.draw.circle(self.screen, (0,0,255), (dx, dy), 15)
            pygame.display.flip()

            # record stimulus onset
            stimulus_time = time.time()
            self.recorder.log_event("stimulus_onset",
                        target_pos=(target_x/W, target_y/H))

            # watch gaze
            time_on_target = 0
            time_on_distractor = 0

            while (time.time() - stimulus_time) * 1000 < self.display_duration_ms:
                gaze = self.recorder.get_latest()
                if gaze:
                     gx = gaze.screen_x * W  # convert to pixels
                     gy = gaze.screen_y * H
        
                     # check if gaze is on target (within 50 pixels)
                     dist_to_target = math.sqrt((gx - target_x)**2 + (gy - target_y)**2)
                     if dist_to_target < 50:
                        time_on_target += 1
        
                     # check if gaze is on any distractor
                     for (dx, dy) in distractors:
                        dist_to_dist = math.sqrt((gx - dx)**2 + (gy - dy)**2)
                        if dist_to_dist < 50:
                            time_on_distractor += 1

            #calculate distractor ratio
            total = time_on_target + time_on_distractor
            if total > 0:
                distractor_ratio = time_on_distractor / total
            else:
                distractor_ratio = 0.0

            #save trial result
            trials.append(TrialResult(
            trial_index = trial_index,
            stimulus_pos = (target_x/W,target_y/H),
            response_time= None,
            correct = None,
            extra = {"distractor_ratio": distractor_ratio} 
            ))

            #blank screen
            self.screen.fill((0,0,0))
            pygame.display.flip()
            self.wait_ms(500)

        #stop recording
        data = self.recorder.stop_recording()

       #return taskresult
        return TaskResult(
        task_name = "distractor",
        trials = trials,
        gaze_data = data,
        duration_s = time.time() - task_start,
        completed = True
        )


