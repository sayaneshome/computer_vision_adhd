export const C = {
  bg: '#0b0f1a',
  panel: '#141a2b',
  panel2: '#1b2338',
  ink: '#e8ecf5',
  muted: '#8b95ad',
  line: '#263149',
  accent: '#5b8cff',
  green: '#35c26b',
  amber: '#f5b940',
  orange: '#ff8a3d',
  red: '#ff5470',
}

export const catStyle = (c) =>
  ({
    low_concern: { label: 'Low concern', color: C.green },
    monitor: { label: 'Monitor', color: C.amber },
    elevated_concern: { label: 'Elevated concern', color: C.orange },
    high_concern: { label: 'High concern', color: C.red },
    insufficient_data: { label: 'Insufficient data', color: C.muted },
  }[c] || { label: 'Insufficient data', color: C.muted })

export const scoreColor = (s) =>
  s < 30 ? C.green : s < 55 ? C.amber : s < 70 ? C.orange : C.red

export const FEATURE_LABEL = {
  fixation_drift_rms: 'Fixation drift',
  gaze_dispersion: 'Gaze dispersion',
  inhibitory_error_rate: 'Inhibitory errors',
  saccade_latency_cv: 'Saccade latency var.',
  rtv_score: 'Reaction-time var.',
  distractor_ratio: 'Distractibility',
  tracking_error_rms: 'Pursuit tracking error',
}
