"""
Convert the Rojas-Libanio et al. (2019) ADHD pupil/gaze dataset
(Pupil_dataset.mat from figshare:7218725) into TSV files compatible
with TDAHLoader / BiomarkerExtractor.

Output columns: time_ms, gaze_x, gaze_y, fixation, pupil_size, left_pupil, right_pupil

Labeling convention (matches TDAHLoader):
  lowercase filename  = ADHD  (off-ADHD or on-ADHD sessions)
  uppercase filename  = Control
"""

import os
import warnings
import h5py
import numpy as np
import pandas as pd

SCREEN_W = 1920
SCREEN_H = 1080
DOWNSAMPLE = 16          # ~1000 Hz → ~62.5 Hz
VELOCITY_THRESHOLD = 30  # pixels/sample; below = fixation

MAT_PATH = "data/raw/adhd_real/Pupil_dataset.mat"
OUT_DIR  = "data/raw/adhd_real/tsv"


def load_groups(f):
    """Return list of 67 group labels in participant order."""
    pd_group = f['Pupil_data/Group']
    groups = []
    for i in range(pd_group.shape[0]):
        ref = pd_group[i, 0]
        label = f[ref][()].tobytes().decode('utf-16-le').strip('\x00')
        groups.append(label)
    return groups


def load_subjects(f):
    """Return list of 67 subject IDs in participant order."""
    pd_subj = f['Pupil_data/Subject']
    subjects = []
    for i in range(pd_subj.shape[0]):
        ref = pd_subj[i, 0]
        arr = f[ref][()]
        name = ''.join(chr(int(c)) for c in arr.flatten())
        subjects.append(name.strip())
    return subjects


def find_task_data_blocks(f):
    """
    Return list of 67 MCOS indices that point to Task_data column arrays.
    Task_data has 4 columns (Time, Diameter, Position, Events).
    Blocks appear every 7 MCOS entries starting at index 2.
    """
    mcos = f['#subsystem#/MCOS'][()]
    blocks = []
    for i in range(mcos.shape[1]):
        try:
            v = f[mcos[0, i]]
            if (v.ndim == 2 and v.shape[1] == 1 and v.dtype == object
                    and v.shape[0] == 4):
                first = f[v[0, 0]]
                if hasattr(first, 'dtype') and first.dtype == np.float64:
                    blocks.append(i)
        except Exception:
            pass
    return blocks


def load_participant_data(f, mcos_idx):
    """
    Load Time, Diameter, Position (X, Y) from one MCOS Task_data block.
    Returns dict with keys time, diameter, gaze_x, gaze_y (all 1-D numpy arrays).
    """
    mcos = f['#subsystem#/MCOS'][()]
    col_refs = f[mcos[0, mcos_idx]][()]   # (4, 1) object refs

    time     = f[col_refs[0, 0]][()].flatten()   # (N,) timestamps
    diameter = f[col_refs[1, 0]][()].flatten()   # (N,) pupil diameter
    position = f[col_refs[2, 0]][()]              # (2, N) gaze x, y

    gaze_x = position[0].flatten()
    gaze_y = position[1].flatten()

    return dict(time=time, diameter=diameter, gaze_x=gaze_x, gaze_y=gaze_y)


def compute_fixation(gaze_x, gaze_y, threshold=VELOCITY_THRESHOLD):
    """Binary fixation flag: 1 where gaze velocity is below threshold."""
    dx = np.diff(gaze_x, prepend=gaze_x[0])
    dy = np.diff(gaze_y, prepend=gaze_y[0])
    velocity = np.sqrt(dx**2 + dy**2)
    return (velocity < threshold).astype(int)


def to_tsv(data, out_path):
    time     = data['time']
    gaze_x   = data['gaze_x']
    gaze_y   = data['gaze_y']
    diameter = data['diameter']

    # remove rows where any key signal is NaN
    valid = (
        np.isfinite(time) &
        np.isfinite(gaze_x) &
        np.isfinite(gaze_y) &
        np.isfinite(diameter) &
        (diameter > 0)
    )

    time     = time[valid]
    gaze_x   = gaze_x[valid]
    gaze_y   = gaze_y[valid]
    diameter = diameter[valid]

    if len(time) == 0:
        return 0

    # downsample
    idx      = np.arange(0, len(time), DOWNSAMPLE)
    time     = time[idx]
    gaze_x   = gaze_x[idx]
    gaze_y   = gaze_y[idx]
    diameter = diameter[idx]

    # normalize gaze to [0, 1]
    gaze_x_n = np.clip(gaze_x / SCREEN_W, 0.0, 1.0)
    gaze_y_n = np.clip(gaze_y / SCREEN_H, 0.0, 1.0)

    # normalize diameter to [0, 1] using 99th-percentile ceiling
    d_max    = np.percentile(diameter, 99)
    diam_n   = np.clip(diameter / (d_max + 1e-6), 0.0, 1.0)

    fixation = compute_fixation(gaze_x, gaze_y)

    # convert time to relative ms from session start
    time_ms  = time - time[0]

    df = pd.DataFrame({
        'time_ms':     time_ms,
        'gaze_x':      gaze_x_n,
        'gaze_y':      gaze_y_n,
        'fixation':    fixation,
        'pupil_size':  diam_n,
        'left_pupil':  diam_n,   # monocular — use same for both
        'right_pupil': diam_n,
    })

    df.to_csv(out_path, sep='\t', index=False)
    return len(df)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    print(f"Opening {MAT_PATH} ...")
    f = h5py.File(MAT_PATH, 'r')

    groups   = load_groups(f)
    subjects = load_subjects(f)
    td_blocks = find_task_data_blocks(f)

    assert len(td_blocks) == 67, f"Expected 67 Task_data blocks, got {len(td_blocks)}"
    print(f"Found {len(td_blocks)} participants  "
          f"(ADHD: {sum(1 for g in groups if 'ADHD' in g)}, "
          f"Ctrl: {sum(1 for g in groups if g == 'Ctrl')})")
    print()

    skipped = 0
    for i, (mcos_idx, group, subj) in enumerate(zip(td_blocks, groups, subjects)):
        is_adhd = 'ADHD' in group

        # lowercase = ADHD, uppercase = control (matches TDAHLoader convention)
        # always use safe sequential IDs to avoid filename collisions
        fname = (f"p{i:03d}.tsv" if is_adhd else f"P{i:03d}.tsv")
        out_path = os.path.join(OUT_DIR, fname)

        try:
            data  = load_participant_data(f, mcos_idx)
            n_rows = to_tsv(data, out_path)
            label = "ADHD" if is_adhd else "Ctrl"
            if n_rows == 0:
                if os.path.exists(out_path): os.remove(out_path)
                print(f"[{i+1:02d}/67] {fname:<22} {label:<6} {group:<10}  SKIPPED (no valid data)")
                skipped += 1
                continue
            print(f"[{i+1:02d}/67] {fname:<22} {label:<6} {group:<10}  {n_rows:>6} rows")
        except Exception as e:
            print(f"[{i+1:02d}/67] {subj} ERROR: {e}")
            skipped += 1

    f.close()
    print(f"\nDone. TSV files written to {OUT_DIR}/  (skipped: {skipped})")


if __name__ == "__main__":
    main()
