# ML pipeline notes (read before trusting the scores)

## What was fixed
The live app extracts **7 task-based biomarkers** (`src/features/extractor.py` →
`FeatureVector`). Previously the trained models in `data/models/` were built on a
**different 28-feature raw-signal set**, so `AttentionClassifier` rejected them at
load time (`imputer.n_features_in_ != 7`) and the app **silently fell back to
rule-based scoring** — the SVM/RF ensemble never actually ran.

Training and inference now share **one 7-feature contract**:

`fixation_drift_rms, gaze_dispersion, inhibitory_error_rate,
prosaccade_latency_cv, rtv_score, distractor_ratio, tracking_error_rms`

defined once in `src/data/loader.py` (`BIOMARKER_NAMES`) and matching
`FeatureVector.to_array()` order. Retrain with:

```
python main.py train data/raw/adhd_real/tsv --output-dir data/models
```

## The train/serve gap (important, honest limitation)
The live biomarkers need **task structure** (antisaccade correctness, prosaccade
reaction times, distractor dwell, pursuit-target error). The public ADHD dataset
(`data/raw/adhd_real/tsv`) is a **continuous pupil/gaze stream with no task
structure**, so only 2 of the 7 features have an exact definition:

| Biomarker | Training (raw stream) | Live (task) | Match |
|---|---|---|---|
| fixation_drift_rms   | RMS dist from centre (fixation samples) | same | exact |
| gaze_dispersion      | sqrt(var_x+var_y)                       | same | exact |
| inhibitory_error_rate| frac. of large impulsive saccades       | antisaccade error rate | **proxy** |
| prosaccade_latency_cv| CV of inter-saccade intervals           | CV of reaction times   | **proxy** |
| rtv_score            | CV of fixation-run durations            | CV of all reaction times | **proxy** |
| distractor_ratio     | frac. of samples in periphery           | dwell time on distractors | **proxy** |
| tracking_error_rms   | RMS gaze vs. its smoothed path          | RMS gaze vs. moving target | **proxy** |

Because 5 features are proxies at train time but exact at serve time, there is a
**distribution shift between training and live use**. Treat ML scores as
illustrative, not diagnostic.

## Data caveats
- **n = 30, imbalanced (22 ADHD / 8 control).** Out-of-fold AUC is low and noisy
  (SVM ≈ 0.34, RF ≈ 0.46 — around/under chance). On this data the ensemble does
  **not** beat the rule-based baseline; it is wired up and consistent, but the
  dataset is too small/mismatched to learn a real signal.
- Labels come from filename case (`p###` = ADHD, `P###` = control). Loader now
  skips files that don't match `<letter><digits>.tsv`.
- `.pkl` files are environment-specific — regenerate them with `train` in the
  same environment that runs the app to avoid scikit-learn version warnings.

## To actually make ML useful (future work)
Either (a) obtain a **task-structured** training dataset so all 7 biomarkers are
computed identically at train and serve time, or (b) log live sessions and train
on those. Until then, the rule-based path is the more trustworthy scorer.
