// Maps raw eye-box iris coordinates -> screen coordinates via a bilinear
// least-squares fit. Terms: [rx, ry, rx*ry, 1] -> tx  and  -> ty.
// Robust for a 5- or 9-point calibration and cheap to evaluate per frame.

function solve4x4(A, b) {
  // Gaussian elimination with partial pivoting for a 4x4 system.
  const n = 4
  const M = A.map((row, i) => [...row, b[i]])
  for (let col = 0; col < n; col++) {
    let piv = col
    for (let r = col + 1; r < n; r++) {
      if (Math.abs(M[r][col]) > Math.abs(M[piv][col])) piv = r
    }
    ;[M[col], M[piv]] = [M[piv], M[col]]
    if (Math.abs(M[col][col]) < 1e-9) continue
    for (let r = 0; r < n; r++) {
      if (r === col) continue
      const f = M[r][col] / M[col][col]
      for (let c = col; c <= n; c++) M[r][c] -= f * M[col][c]
    }
  }
  return M.map((row, i) => (Math.abs(M[i][i]) < 1e-9 ? 0 : row[n] / M[i][i]))
}

function fitAxis(samples, targetKey) {
  // Normal equations for least squares: (Xᵀ X) w = Xᵀ y
  const XtX = Array.from({ length: 4 }, () => [0, 0, 0, 0])
  const Xty = [0, 0, 0, 0]
  for (const s of samples) {
    const phi = [s.rx, s.ry, s.rx * s.ry, 1]
    const y = s[targetKey]
    for (let i = 0; i < 4; i++) {
      Xty[i] += phi[i] * y
      for (let k = 0; k < 4; k++) XtX[i][k] += phi[i] * phi[k]
    }
  }
  return solve4x4(XtX, Xty)
}

export class Calibrator {
  constructor() {
    this.wx = null
    this.wy = null
    this.fitted = false
  }

  // samples: [{ rx, ry, tx, ty }]
  fit(samples) {
    if (!samples || samples.length < 4) return false
    this.wx = fitAxis(samples, 'tx')
    this.wy = fitAxis(samples, 'ty')
    this.fitted = this.wx.some((v) => v !== 0)
    return this.fitted
  }

  transform(rx, ry) {
    if (!this.fitted) return [rx, ry]
    const phi = [rx, ry, rx * ry, 1]
    const x = phi.reduce((a, p, i) => a + p * this.wx[i], 0)
    const y = phi.reduce((a, p, i) => a + p * this.wy[i], 0)
    return [Math.min(1, Math.max(0, x)), Math.min(1, Math.max(0, y))]
  }
}
