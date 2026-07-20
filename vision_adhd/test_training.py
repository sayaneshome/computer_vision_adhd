import os
import numpy as np
import pandas as pd
from src.models.train import ModelTrainer


def create_fake_dataset(data_dir, n_participants=10):
    """Generate fake TSV files - half ADHD-like (lowercase), half control (uppercase)."""
    os.makedirs(data_dir, exist_ok=True)
    np.random.seed(42)

    for i in range(n_participants):
        n_rows = 200
        time_ms = np.arange(0, n_rows * 16, 16)  # ~60Hz sampling

        if i < n_participants // 2:
            # ADHD-like: more erratic, drifting gaze
            gaze_x = np.cumsum(np.random.randn(n_rows) * 0.05) % 1.0
            gaze_y = np.cumsum(np.random.randn(n_rows) * 0.05) % 1.0
            filename = f"s{i:03d}.tsv"  # lowercase = ADHD
        else:
            # control: stable gaze near center
            gaze_x = 0.5 + np.random.randn(n_rows) * 0.02
            gaze_y = 0.5 + np.random.randn(n_rows) * 0.02
            filename = f"S{i:03d}.tsv"  # uppercase = control

        fixation = (np.random.rand(n_rows) > 0.3).astype(int)
        pupil_size = 3.0 + np.random.randn(n_rows) * 0.3
        left_pupil = pupil_size + np.random.randn(n_rows) * 0.05
        right_pupil = pupil_size + np.random.randn(n_rows) * 0.05

        df = pd.DataFrame({
            'time_ms': time_ms,
            'gaze_x': gaze_x,
            'gaze_y': gaze_y,
            'fixation': fixation,
            'pupil_size': pupil_size,
            'left_pupil': left_pupil,
            'right_pupil': right_pupil
        })

        df.to_csv(os.path.join(data_dir, filename), sep='\t', index=False)

    print(f"Created {n_participants} fake participant files in {data_dir}")


# create fake dataset
create_fake_dataset("data/raw/tdah_fake", n_participants=10)

# run training pipeline (write to a throwaway dir so we never clobber the
# real models in data/models)
trainer = ModelTrainer()
trainer.train("data/raw/tdah_fake", "data/models_test", cv_folds=2)

print("\nTraining pipeline test complete!")