import numpy as np
from src.gaze.tracker import GazePoint, GazeData
from src.tasks.base import TaskResult, TrialResult
from src.features.extractor import FeatureExtractor, FeatureVector

def test_high_drift_fixation():
    # create fake gaze data with points FAR from center
    gaze_data = GazeData(task_name="fixation")
    
    # add 10 points, all far from center (0.5, 0.5)
    for i in range(10):
        point = GazePoint(
            timestamp=float(i),
            screen_x=0.9,  # far right, should be 0.5
            screen_y=0.9,  # far down, should be 0.5
            raw_left_iris=(0.5, 0.5),
            raw_right_iris=(0.5, 0.5)
        )
        gaze_data.add_point(point)

    # wrap in TaskResult
    fixation_result = TaskResult(
       task_name="fixation",
       trials=[],
       gaze_data=gaze_data,
       duration_s=10.0,
       completed=True
    )
    
    # put in the dict that compute() expects
    task_results = {"fixation": fixation_result}
    
    # run the extractor
    extractor = FeatureExtractor()
    features = extractor.compute(task_results)
    
    # check the result
    print(f"fixation_drift_rms = {features.fixation_drift_rms}")
    assert features.fixation_drift_rms > 0.3

def test_zero_antisaccade_errors():
    # create 10 trials, all CORRECT (no errors)
    trials = []
    for i in range(10):
        trials.append(TrialResult(
            trial_index=i,
            stimulus_pos=(0.5, 0.5),
            response_time=0.3,
            correct=True,  # every trial is correct!
            extra={"side": 1}
        ))
    
    # wrap in TaskResult (gaze_data not needed for this feature)
    antisaccade_result = TaskResult(
        task_name="antisaccade",
        trials=trials,
        gaze_data=GazeData(task_name="antisaccade"),  # empty, but required
        duration_s=10.0,
        completed=True
    )
    
    task_results = {"antisaccade": antisaccade_result}
    
    extractor = FeatureExtractor()
    features = extractor.compute(task_results)
    
    print(f"inhibitory_error_rate = {features.inhibitory_error_rate}")
    assert features.inhibitory_error_rate == 0.0

def test_identical_response_times():
    # create 10 prosaccade trials, all with SAME response time
    trials = []
    for i in range(10):
        trials.append(TrialResult(
            trial_index=i,
            stimulus_pos=(0.5, 0.5),
            response_time=0.3,  # always exactly 0.3!
            correct=True,
            extra={"side": 1}
        ))
    
    prosaccade_result = TaskResult(
        task_name="prosaccade",
        trials=trials,
        gaze_data=GazeData(task_name="prosaccade"),
        duration_s=10.0,
        completed=True
    )
    
    task_results = {"prosaccade": prosaccade_result}
    
    extractor = FeatureExtractor()
    features = extractor.compute(task_results)
    
    print(f"rtv_score = {features.rtv_score}")
    assert features.rtv_score < 1e-10

if __name__ == "__main__":
    test_high_drift_fixation()
    print("Test 1 passed!\n")
    
    test_zero_antisaccade_errors()
    print("Test 2 passed!\n")
    
    test_identical_response_times()
    print("Test 3 passed!\n")
    
    print("All tests passed!")