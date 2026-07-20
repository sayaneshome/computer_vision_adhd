from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional
import time
from src.gaze.tracker import GazeData
import pygame

@dataclass
class TrialResult:
    """Stores the result of one single trial within a task."""
    trial_index: int
    stimulus_pos: tuple
    response_time: Optional[float]
    correct: Optional[bool]
    extra: dict

@dataclass
class TaskResult:
    """Stores the complete result of one full task."""
    task_name : str
    trials : list
    gaze_data : GazeData
    duration_s : float
    completed : bool

class BaseTask(ABC):
    """Abstract base class that all cognitive tasks inherit from"""
    def __init__(self, cfg, screen, recorder):
        self.cfg = cfg
        self.screen = screen
        self.recorder = recorder

    @abstractmethod
    def run(self):
        #run full task and return TaskResult
        pass

    def get_screen_size(self):
        #Get screen width and height in pixels
        return self.screen.get_size()

    def draw_fixation_cross(self, x, y, size=20, color=(255,255,255)):
        #draw a + fixation cross at position (x, y)
        pygame.draw.line(self.screen, color,
                     (x - size, y), (x + size, y), 2)
        pygame.draw.line(self.screen, color,
                     (x, y - size), (x, y + size), 2)

    def wait_ms(self, duration_ms):
        #Wait for duration_ms milliseconds while keeping pygame responsive
        start = time.time()
        while (time.time() - start) * 1000 < duration_ms:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return False
        return True
    
