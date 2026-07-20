import time
import numpy as np
import cv2
import mediapipe as mp
from dataclasses import dataclass , field

@dataclass
class GazePoint: 
    """A single moment of gaze data - where eyes were looking at one point in time."""
    timestamp : float
    screen_x : float
    screen_y : float
    raw_left_iris : tuple
    raw_right_iris : tuple
    confidence : float = 1.0
    head_yaw : float = 0.0
    head_pitch : float = 0.0

@dataclass
class GazeData: 
    """A collection of GazePoints for one task, with helper methods to analyse them."""
    task_name: str
    points :  list = field(default_factory=list)
    events :  list = field(default_factory=list)

    def add_point(self, point:GazePoint):
        self.points.append(point)

    def add_event(self, event:dict):
        self.events.append(event)

    def log_event(self, event_type:str , **kwargs):
        event = {
            "type" : event_type,
            "timestamp" : time.time(),
            **kwargs
        }
        self.events.append(event)

    @property
    def timestamps(self):
        #grab timestamp from every point
        return np.array([p.timestamp for p in self.points])
    
    @property
    def screen_x(self):
        #grab screen_x from every point
        return np.array([p.screen_x for p in self.points])
    
    @property
    def screen_y(self):
         #grab screen_y from every point
        return np.array([p.screen_y for p in self.points])
    
    @property
    def screen_xy(self):
        #combine x and y
        return np.column_stack([self.screen_x, self.screen_y])
    
    def slice_by_time(self, t_start:float , t_end:float):
        #points between two timestamps
        filtered_points = [
            p for p in self.points
            if p.timestamp<t_end and p.timestamp>t_start
        ]
        new_data = GazeData(task_name=self.task_name)
        new_data.points = filtered_points
        return new_data

    def high_confidence(self, min_conf:float =0.5):
        # points where confidence is high enough
        filtered_points = [
            p for p in self.points
            if p.confidence>min_conf
        ]
        new_data = GazeData(task_name=self.task_name)
        new_data.points = filtered_points
        return new_data
    
    def to_dict(self):
        #convert points into plain dictionary
        return {
            "task_name" : self.task_name ,
            "points" : [
                {
                    "timestamp" : p.timestamp,
                    "screen_x" : p.screen_x ,
                    "screen_y" : p.screen_y ,
                    "raw_left_iris" : p.raw_left_iris ,
                    "raw_right_iris" : p.raw_right_iris ,
                    "confidence" : p.confidence ,
                    "head_yaw" : p.head_yaw ,
                    "head_pitch" : p.head_pitch
                }
                for p in self.points
            ] ,
            "events" : self.events
        }
    
class GazeTracker : 
    """Opens the webcam, runs MediaPipe face detection, and converts iris positions into GazePoints."""
    def __init__(self , config : dict):
        self._mp_face_mesh = mp.solutions.face_mesh   # mediapipe library
        self.cfg = config   # saves config.yaml settings 
        self.cap = None   # webcam connection       
        self.face_mesh = None   # face detector)
        self.calibration = None   # maps raw eye position to screen position

        #store previous position - used to reduce jitters
        self._smoothed_x = None  
        self._smoothed_y = None
        self._alpha = config['gaze']['smoothing'] #controls smoothing

        #eye boundary landmarks
        self.L_OUTER  = 33
        self.L_INNER  = 133
        self.L_TOP    = 159
        self.L_BOTTOM = 145
        self.R_INNER  = 362
        self.R_OUTER  = 263
        self.R_TOP    = 386
        self.R_BOTTOM = 374


    def start(self) :
        #starts camera and returns bool
        #get settings from config_yaml
        camera_id = self.cfg['webcam']['camera_id']
        width = self.cfg['webcam']['width']
        height = self.cfg['webcam']['height']
        
        #connect to webcam
        self.cap = cv2.VideoCapture(camera_id)

        if not self.cap.isOpened():
            print("Error : Could not open camera")
            return False
        
        #tell webcam the resolution
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        
        #create mediapipe face detector(detect face-including iris landmarks)
        self.face_mesh = self._mp_face_mesh.FaceMesh(
            max_num_faces = 1,
            refine_landmarks = True ,
            min_detection_confidence = 0.5 ,
            min_tracking_confidence = 0.5
        )
        print("GazeTracker started successfully")
        return True

    def stop(self):
        #releases camera and closes mediapipe
        if self.cap:
            self.cap.release()
        if self.face_mesh:
            self.face_mesh.close()
        print("GazeTracker stopped.")

    def get_frame(self):
        #reads on frame from webcam
        if not self.cap:
            return None
        success, frame = self.cap.read()
        if not success:
            return None
        return frame
    
    def set_calibration(self, calibration):
        self.calibration = calibration

    def reset_smoothing(self):
        #clearing memory between tasks
        self._smoothed_x = None
        self._smoothed_y = None

    def process_frame(self, frame):
        #takes frame, finds iris landmarks and returns gazepoint
        if frame is None:
            return None
        
        #converts bgr ro rgb
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # run face mesh
        results = self.face_mesh.process(rgb_frame)

        #check for face
        if not results.multi_face_landmarks:
            return None
        
        #get 478 landmarks
        landmarks = results.multi_face_landmarks[0].landmark

        #get image dimensions 
        h, w = frame.shape[:2]

        #left iris centre(468-472)
        left_iris_x = np.mean([landmarks[i].x for i in range(468,473)])
        left_iris_y = np.mean([landmarks[i].y for i in range(468,473)])

        #convert to pixels
        left_iris_px_x = left_iris_x * w
        left_iris_px_y = left_iris_y * h

        #right iris centre(473-477)
        right_iris_x = np.mean([landmarks[i].x for i in range(473,478)])
        right_iris_y = np.mean([landmarks[i].y for i in range(473,478)])

        #convert to pixels
        right_iris_px_x = right_iris_x * w
        right_iris_px_y = right_iris_y * h

        #left eye boundary in pixels
        l_outer_x = landmarks[self.L_OUTER].x * w
        l_inner_x = landmarks[self.L_INNER].x * w
        l_top_y = landmarks[self.L_TOP].y * h
        l_bot_y = landmarks[self.L_BOTTOM].y * h

        #left eye width and height
        eye_width_l = abs(l_inner_x - l_outer_x)
        eye_height_l = abs(l_bot_y - l_top_y)

        if eye_width_l <1 or eye_height_l < 1:
            return None

        #normalize left iris position within eye box
        norm_left_x = (left_iris_px_x - l_outer_x)/ eye_width_l
        norm_left_y = (left_iris_px_y - l_top_y)/ eye_height_l

        #right eye boundary in pixels
        r_inner_x = landmarks[self.R_INNER].x * w
        r_outer_x = landmarks[self.R_OUTER].x * w
        r_top_y = landmarks[self.R_TOP].y * h
        r_bot_y = landmarks[self.R_BOTTOM].y * h

        #right eye width and height
        eye_width_r = abs(r_inner_x - r_outer_x)
        eye_height_r = abs(r_bot_y - r_top_y)

        if eye_width_r <1 or eye_height_r < 1:
            return None

        #normalize right iris position within eye box
        norm_right_x = (right_iris_px_x - r_outer_x)/ eye_width_r
        norm_right_y = (right_iris_px_y - r_top_y)/ eye_height_r

        #average both eyes
        raw_x = (norm_left_x + norm_right_x) / 2.0
        raw_y = (norm_left_y + norm_right_y) / 2.0

        #mirror x
        raw_x = 1.0 - raw_x

        #apply calibration mapping before smoothing
        if self.calibration and self.calibration.is_fitted:
            raw_x, raw_y = self.calibration.transform(raw_x, raw_y)

        #apply smoothing
        if self._smoothed_x is None:
            self._smoothed_x = raw_x
            self._smoothed_y = raw_y
        else:
            self._smoothed_x = (self._alpha * self._smoothed_x +
                                (1 - self._alpha) * raw_x)
            self._smoothed_y = (self._alpha * self._smoothed_y +
                                (1 - self._alpha) * raw_y)

        #confidence: eye openness ratio (drops on blinks/partial closure)
        openness_l = eye_height_l / (eye_width_l + 1e-6)
        openness_r = eye_height_r / (eye_width_r + 1e-6)
        confidence = float(np.clip(min(openness_l, openness_r) / 0.3, 0.0, 1.0))

        #head pose estimation:

        nose_tip = landmarks[4]
       
        #midpoint of both eyes
        left_eye_cx = (landmarks[self.L_OUTER].x + landmarks[self.L_INNER].x)/2
        right_eye_cx = (landmarks[self.R_OUTER].x + landmarks[self.R_INNER].x)/2
        eye_midpoint_x = (left_eye_cx + right_eye_cx)/2
        eye_midpoint_y = (landmarks[self.L_TOP].y + landmarks[self.R_TOP].y)/2
        
        #diff between outer corners
        eye_span = abs(landmarks[self.R_OUTER].x - landmarks[self.L_OUTER].x)
        
        chin = landmarks[152]
        face_height = abs(chin.y - eye_midpoint_y)
        
        #nose deviation from midpoint
        head_yaw = (nose_tip.x - eye_midpoint_x) / (eye_span + 1e-6)
        head_pitch = (nose_tip.y - eye_midpoint_y) / (face_height + 1e-6)


        #makes GazePoint Object
        return GazePoint(
            timestamp=time.time(),
            screen_x=float(np.clip(self._smoothed_x, 0.0, 1.0)),
            screen_y=float(np.clip(self._smoothed_y, 0.0, 1.0)),
            raw_left_iris=(float(norm_left_x), float(norm_left_y)),
            raw_right_iris=(float(norm_right_x), float(norm_right_y)),
            confidence=confidence,
            head_yaw=float(head_yaw),
            head_pitch=float(head_pitch)
        )
    
    def get_gaze_point(self):
        #get frame and process it at once
        frame = self.get_frame()
        return self.process_frame(frame)
        



        