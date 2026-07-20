import os
import glob
import re
import numpy as np
import pandas as pd
from dataclasses import dataclass


# The 7 biomarkers, in the SAME order as features.extractor.FeatureVector.to_array().
# Training and live inference MUST agree on this order for the ML models to be valid.
BIOMARKER_NAMES = [
    "fixation_drift_rms",
    "gaze_dispersion",
    "inhibitory_error_rate",
    "prosaccade_latency_cv",
    "rtv_score",
    "distractor_ratio",
    "tracking_error_rms",
]

REQUIRED_COLUMNS = {"time_ms", "gaze_x", "gaze_y", "fixation", "pupil_size"}

# Files are named <letter><digits>.tsv, e.g. p000.tsv / P045.tsv (real set) or
# s000.tsv / S000.tsv (synthetic tests). Lowercase first letter = ADHD, uppercase
# = control. Names without a leading letter + digits (e.g. "..tsv") are skipped.
_FILENAME_RE = re.compile(r"^([a-zA-Z])\d+\.tsv$")

CENTER = 0.5                 # screen centre in normalised [0, 1] coords
PERIPHERY_RADIUS = 0.35      # distance from centre that counts as "periphery"
IMPULSIVE_AMPLITUDE = 0.30   # saccade amplitude (norm units) that counts as impulsive


@dataclass
class ParticipantRecord:
    """Raw eye-tracking data for one participant, with their ADHD label."""
    participant_id: str
    label: int          # 1 = ADHD, 0 = control
    data: pd.DataFrame   # raw TSV: time_ms, gaze_x, gaze_y, fixation, pupil_size, ...


class TDAHLoader:
    """Loads the TDAH eye-tracking dataset from a folder of TSV files."""

    def __init__(self, data_dir):
        self.data_dir = data_dir

    def load_all(self):
        """Read every well-formed p###/P###.tsv file in data_dir.

        Labelling convention (from convert_adhd_dataset.py):
          lowercase first letter (p###) = ADHD (1)
          uppercase first letter (P###) = control (0)
        Files that don't match the naming pattern or lack the required
        columns are skipped with a warning rather than silently mislabelled.
        """
        records = []
        for filepath in sorted(glob.glob(os.path.join(self.data_dir, "*.tsv"))):
            filename = os.path.basename(filepath)

            m = _FILENAME_RE.match(filename)
            if m is None:
                print(f"  skip (unexpected name): {filename}")
                continue

            df = pd.read_csv(filepath, sep="\t")
            if not REQUIRED_COLUMNS.issubset(df.columns):
                missing = REQUIRED_COLUMNS - set(df.columns)
                print(f"  skip (missing columns {missing}): {filename}")
                continue

            label = 1 if m.group(1).islower() else 0
            records.append(ParticipantRecord(
                participant_id=filename[:-4],
                label=label,
                data=df,
            ))
        return records

    def get_feature_matrix(self, records):
        """Convert a list of ParticipantRecords into X, y, feature_names.

        X uses the 7 biomarkers (BIOMARKER_NAMES) so that models trained here
        are directly usable by the live AttentionClassifier.
        """
        extractor = BiomarkerExtractor()
        feature_rows = [extractor.extract(r.data) for r in records]
        X = np.array(feature_rows, dtype=float)
        y = np.array([r.label for r in records], dtype=int)
        return X, y, list(BIOMARKER_NAMES)


class BiomarkerExtractor:
    """Computes the 7 live biomarkers from a raw gaze/pupil TSV stream.

    Two of the seven map exactly onto the live definitions in
    features.extractor.FeatureExtractor:
        * fixation_drift_rms   — RMS distance from screen centre (fixation samples)
        * gaze_dispersion      — sqrt(var_x + var_y)

    The other five are computed in the live app from TASK STRUCTURE
    (trial correctness, response times, distractor dwell, pursuit target) that
    the raw continuous dataset does not contain. They are therefore approximated
    from raw gaze dynamics as documented per method below. This introduces a
    train/serve gap (see NOTES_ML.md); the proxies are chosen to track the same
    underlying construct (impulsivity, timing variability, distractibility,
    tracking instability) so the model remains meaningful, not exact.
    """

    def feature_names(self):
        return list(BIOMARKER_NAMES)

    # -- shared kinematics ---------------------------------------------------
    def _kinematics(self, df):
        x = df["gaze_x"].to_numpy(dtype=float)
        y = df["gaze_y"].to_numpy(dtype=float)
        t = df["time_ms"].to_numpy(dtype=float)
        if len(x) < 3:
            return None
        dt = np.diff(t) / 1000.0
        dt[dt <= 0] = 1e-6
        dx, dy = np.diff(x), np.diff(y)
        dist = np.sqrt(dx ** 2 + dy ** 2)      # per-step displacement (norm units)
        speed = dist / dt
        # saccades = fast steps (> mean + 2 std), same rule as the live/rich model
        thr = np.mean(speed) + 2.0 * np.std(speed)
        sacc_mask = speed > thr
        return dict(x=x, y=y, t=t, dist=dist, speed=speed,
                    sacc_mask=sacc_mask, t_step=t[1:])

    # -- exact matches to live definitions -----------------------------------
    def _fixation_drift_rms(self, df):
        fix = df["fixation"].to_numpy(dtype=float)
        x = df["gaze_x"].to_numpy(dtype=float)
        y = df["gaze_y"].to_numpy(dtype=float)
        sel = fix == 1
        if sel.sum() == 0:
            sel = np.ones(len(x), dtype=bool)   # fall back to whole stream
        d = np.sqrt((x[sel] - CENTER) ** 2 + (y[sel] - CENTER) ** 2)
        return float(np.sqrt(np.mean(d ** 2)))

    def _gaze_dispersion(self, df):
        x = df["gaze_x"].to_numpy(dtype=float)
        y = df["gaze_y"].to_numpy(dtype=float)
        return float(np.sqrt(np.var(x) + np.var(y)))

    # -- documented proxies for the task-derived biomarkers ------------------
    def _inhibitory_error_rate(self, k):
        # PROXY: fraction of saccades that are large impulsive jumps. Stands in
        # for antisaccade inhibition failures (reflexive, poorly-suppressed movements).
        amps = k["dist"][k["sacc_mask"]]
        if len(amps) == 0:
            return float("nan")
        return float(np.mean(amps > IMPULSIVE_AMPLITUDE))

    def _prosaccade_latency_cv(self, k):
        # PROXY: variability of the time BETWEEN saccade onsets. Stands in for
        # the trial-to-trial variability of prosaccade reaction time.
        onset_t = k["t_step"][k["sacc_mask"]]
        if len(onset_t) < 3:
            return float("nan")
        intervals = np.diff(onset_t)
        if len(intervals) < 2:
            return float("nan")
        return float(np.std(intervals) / (np.mean(intervals) + 1e-6))

    def _rtv_score(self, df):
        # PROXY: reaction-time variability -> variability of fixation-run
        # durations (a separate temporal-variability channel from saccade timing).
        fix = df["fixation"].to_numpy(dtype=float)
        durations, run = [], 0
        for f in fix:
            if f == 1:
                run += 1
            elif run > 0:
                durations.append(run); run = 0
        if run > 0:
            durations.append(run)
        if len(durations) < 2:
            return float("nan")
        durations = np.array(durations, dtype=float)
        return float(np.std(durations) / (np.mean(durations) + 1e-6))

    def _distractor_ratio(self, df):
        # PROXY: fraction of gaze samples dwelling in the periphery (away from
        # centre). Stands in for time spent looking at distractors.
        x = df["gaze_x"].to_numpy(dtype=float)
        y = df["gaze_y"].to_numpy(dtype=float)
        d = np.sqrt((x - CENTER) ** 2 + (y - CENTER) ** 2)
        return float(np.mean(d > PERIPHERY_RADIUS))

    def _tracking_error_rms(self, df):
        # PROXY: pursuit instability -> RMS deviation of gaze from its own
        # smoothed (moving-average) trajectory. Jerky tracking -> larger value.
        x = df["gaze_x"].to_numpy(dtype=float)
        y = df["gaze_y"].to_numpy(dtype=float)
        if len(x) < 5:
            return float("nan")
        w = 5
        kern = np.ones(w) / w
        sx = np.convolve(x, kern, mode="same")
        sy = np.convolve(y, kern, mode="same")
        err = np.sqrt((x - sx) ** 2 + (y - sy) ** 2)
        return float(np.sqrt(np.mean(err ** 2)))

    def extract(self, df):
        """Return the 7 biomarkers as a list, in BIOMARKER_NAMES order."""
        k = self._kinematics(df)
        nan = float("nan")
        return [
            self._fixation_drift_rms(df),
            self._gaze_dispersion(df),
            self._inhibitory_error_rate(k) if k else nan,
            self._prosaccade_latency_cv(k) if k else nan,
            self._rtv_score(df),
            self._distractor_ratio(df),
            self._tracking_error_rms(df),
        ]
