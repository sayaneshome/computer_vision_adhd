import numpy as np
import pygame
import time

class Calibration:
    """Maps raw eye positions to screen coordinates using 9-point polynomial fitting."""
    def __init__(self, config: dict) :
        #save config settings
        self.cfg = config

        #colleted during calibration
        self.raw_points = []
        self.screen_points = []

        #created after fitting
        self.is_fitted = False
        self._coeffs_x = None
        self._coeffs_y = None

    def add_sample(self, raw_x: float, raw_y: float,
                   screen_x: float , screen_y: float) :
        #saves raw and screen
        self.raw_points.append([raw_x, raw_y])
        self.screen_points.append([screen_x, screen_y])

    def _make_features(self, pts: np.ndarray) :
        #builds feature matrix(curved mapping)
        x = pts[:, 0]
        y = pts[:, 1] 
        #stack all 6 terms into matrix
        return np.column_stack([
            np.ones(len(pts)),
            x,
            y,
            x*y,
            x**2,
            y**2
        ])
    
    def fit(self):
        if len(self.raw_points) < 4:
            print("Need atleast 4 calibration points")
            return False
        
        raw = np.array(self.raw_points)
        screen = np.array(self.screen_points)
        
        #builds feature matrix
        features = self._make_features(raw)

        #finds best coefficients
        self._coeffs_x,_,_,_ = np.linalg.lstsq(
            features, screen[:,0], rcond = None
        )
        self._coeffs_y,_,_,_ = np.linalg.lstsq(
            features, screen[:, 1], rcond = None
        )

        #mark calibration as done
        self.is_fitted = True
        print("Calibration fitted successfully")
        return True
        
    def transform(self, raw_x: float, raw_y: float) :
        if not self.is_fitted:
            return raw_x, raw_y
        
        #build features for this single point
        features = np.array([
            1,
            raw_x,
            raw_y,
            raw_x * raw_y,
            raw_x ** 2,
            raw_y ** 2
        ])

        #applying formula(multiplies and sums)
        cal_x = float(np.dot(features, self._coeffs_x))
        cal_y = float(np.dot(features, self._coeffs_y))

        #clamps to valid screen range
        cal_x = max(0.0, min(1.0, cal_x))
        cal_y = max(0.0, min(1.0, cal_y))
        return cal_x, cal_y
    
    def run(self, screen, tracker):
        #get screen dimensions
        W, H = screen.get_size()

        #get timing settings
        dwell_ms = self.cfg['gaze']['calibration_dwell_ms']
        warmup_ms = self.cfg['gaze']['warmup_ms']

        #controlling frame rate
        clock = pygame.time.Clock()

        #9 points
        points = [
            (0.1,0.1), (0.5,0.1), (0.9,0.1),
            (0.1,0.5), (0.5,0.5), (0.9,0.5),
            (0.1,0.9), (0.5,0.9), (0.9,0.9)
        ]

        for point_index, (px, py) in enumerate(points):
            #convert fractions to pixels
            dot_x = int(px * W)
            dot_y = int(py * H)

            #reset smoothing
            tracker.reset_smoothing()

            #record starting time for dot
            start_time = time.time()

            collected_samples = []

            while True:
                #calculate elapsed time
                elapsed_ms = (time.time() - start_time)*1000

                #handle quit events
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        return False
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        return False
                    
                #fill screen w dark bg
                screen.fill((30,30,30))

                #calculate progression through dwell time
                progress = min(elapsed_ms / dwell_ms, 1.0)

                #draw dot
                self._draw_calibration_point(
                    screen, dot_x, dot_y, progress, point_index
                )

                #update display
                pygame.display.flip()

                #run at 60 fps
                clock.tick(60)

                #collect after warmp up period
                if elapsed_ms > warmup_ms:
                    gaze = tracker.get_gaze_point()
                    if gaze and gaze.confidence >= 0.5:
                        collected_samples.append(gaze)
                        
                if elapsed_ms >= dwell_ms:
                    break

            #use median of collected samples
            if collected_samples:
                # mirror + average both irises, matching process_frame's raw_x/raw_y
                raw_xs = [1.0 - (g.raw_left_iris[0] + g.raw_right_iris[0]) / 2.0
                          for g in collected_samples]
                raw_ys = [(g.raw_left_iris[1] + g.raw_right_iris[1]) / 2.0
                          for g in collected_samples]

                median_raw_x = float(np.median(raw_xs))
                median_raw_y = float(np.median(raw_ys))

                self.add_sample(median_raw_x, median_raw_y, px, py)
            else:
                print(f"Warning: no gaze detected for calibration point {point_index + 1}/9 — skipping")
            
        return self.fit()
    
    def _draw_calibration_point(self, screen, x, y, progress, index):

        #colours
        WHITE = (255, 255, 255)
        GREEN = (0, 200, 100)
        GRAY  = (100, 100, 100)

        outer_radius = 20
        #growing ineer circle
        inner_radius = int(outer_radius * progress)
        #grey outer circle
        pygame.draw.circle(screen,(100,100,100),(x,y), outer_radius)
        #green growing ineer circle
        pygame.draw.circle(screen,(0,200,100),(x,y),inner_radius)
        #white outline
        pygame.draw.circle(screen,(255,255,255),(x,y),outer_radius,2)

        #show point number
        font = pygame.font.Font(None, 24)
        text = font.render(f"{index + 1}/9", True, WHITE)
        screen.blit(text, (x + 25, y - 10))



