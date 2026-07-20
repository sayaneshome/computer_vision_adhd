import time
import pygame
import math
from src.tasks.base import BaseTask, TaskResult, TrialResult
from src.gaze.recorder import GazeRecorder

class SmoothPursuitTask(BaseTask):
    """Smooth pursuit task - user follows a dot moving in a circle."""
    def __init__ (self, cfg, screen, recorder):
        super().__init__(cfg, screen, recorder)
        self.duration_s = cfg['tasks']['pursuit']['duration_s']
        
    def run(self):
        #start recording
        self.recorder.start_recording("pursuit")

        #dimensions
        W, H = self.get_screen_size()
        cx = W // 2
        cy = H // 2

        #radius size
        radius = int(min(W, H) * 0.35 )

        task_start = time.time()
        clock = pygame.time.Clock()

        while time.time() - task_start < self.duration_s :
            #time passed
            t = time.time() - task_start
            
            #target trajectory
            angle = 2 * math.pi * t / 5.0
            target_x = int(cx + radius * math.cos(angle))
            target_y = int(cy + radius * math.sin(angle))

            #draw
            self.screen.fill((0,0,0))
            pygame.draw.circle(self.screen , (0,255,0) , (target_x,target_y) , 15)
            pygame.display.flip()

            #log
            self.recorder.log_event("target_pos",
                                    position=(target_x/W, target_y/H))
            
            #handle quit events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    break

            clock.tick(60)
            
        #stop recording
        data = self.recorder.stop_recording()

        #return taskresult
        return TaskResult(
            task_name = "pursuit",
        trials = [],
        gaze_data = data,
        duration_s = time.time() - task_start,
        completed = True
    )
        

         
              


