import time
import pygame
from src.tasks.base import BaseTask, TaskResult, TrialResult
from src.gaze.recorder import GazeRecorder

class FixationTask(BaseTask):
    """Fixation task - user stares at a central dot"""
    def __init__(self, cfg, screen, recorder):
        super().__init__(cfg, screen, recorder)
        self.n_blocks = cfg['tasks']['fixation']['n_blocks']
        self.block_duration_s = cfg['tasks']['fixation']['block_duration_s']

    def run(self):
        #start recording
        self.recorder.start_recording("fixation")

        #get screen centre
        W, H = self.get_screen_size()
        cx = W // 2
        cy = H // 2

        #tracker start time
        task_start = time.time()

        for block_index in range(self.n_blocks):
            #log when fixation starts
            self.recorder.log_event("fixation_onset",
                                    target_pos = (cx/W, cy/H),
                                    block = block_index)
        
            #draw white filled circle at centre
            self.screen.fill((0,0,0))
            pygame.draw.circle(self.screen, (255,255,255), (cx,cy), 15)
            pygame.display.flip()

            #wait
            self.wait_ms(self.block_duration_s * 1000)

            #log
            self.recorder.log_event("fixation_offset", block=block_index)

            #blank screen for 1 sec
            self.screen.fill((0,0,0))
            pygame.display.flip()
            self.wait_ms(1000)

        #stop recording
        data = self.recorder.stop_recording()

        #return taskresult
        return TaskResult(
            task_name = "fixation",
            trials = [],
            gaze_data = data,
            duration_s = time.time() - task_start,
            completed = True
        )