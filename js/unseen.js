// What the closed body hides. model/inside.json, written by scripts/inside.mjs, says for each object from which directions it can be seen
// while the parts that cover it (`by`) are all in place. Without that file, or with a part of `by` off, moved or see-through, everything is drawn.
// Directions are the cells of a sphere folded out to a square of N by N
const fold = v => v < 0 ? -1 : 1;
export function cell(x, y, z, N) {
  const s = Math.abs(x) + Math.abs(y) + Math.abs(z); let u = x / s, v = z / s; if (y < 0) [u, v] = [(1 - Math.abs(v)) * fold(u), (1 - Math.abs(u)) * fold(v)];
  const at = w => Math.min(N - 1, Math.floor((w + 1) / 2 * N)); return at(v) * N + at(u);
}
export function direction(col, row, N) {
  let u = col / N * 2 - 1, v = row / N * 2 - 1; const y = 1 - Math.abs(u) - Math.abs(v); if (y < 0) [u, v] = [(1 - Math.abs(v)) * fold(u), (1 - Math.abs(u)) * fold(v)];
  const L = Math.hypot(u, y, v); return [u / L, y / L, v / L];
}
// how far a line of sight may lean away from the line to the middle of an object: the file allows for this much on top of its cells
export const LEAN = 4 * Math.PI / 180;

export function unseen(file, nodes, home) {
  const list = {}; for (const n in file?.seen) list[n] = Uint8Array.from(atob(file.seen[n]), c => c.charCodeAt(0));
  const near = Math.sin(LEAN), inPlace = n => { const o = nodes[n], h = home[n]; return !!o && o.visible && !o.fade.k && !o.fade.to && o.position.equals(h.p) && o.quaternion.equals(h.q) && o.meshes.every(m => m.material === m.userData.base || m.userData.skin && m.userData.skin.opacity === m.userData.base.opacity); };
  return {
    // does it hold for this picture? Only from outside the car
    holds(eye) { if (!file) return false; const [a, b, c, d, e, f] = file.box; return (eye.x < a || eye.y < b || eye.z < c || eye.x > d || eye.y > e || eye.z > f) && file.by.every(inPlace); },
    hides(n, eye) {
      const bits = list[n], o = nodes[n], h = home[n]; if (!bits || o.fade.k || !o.position.equals(h.p) || !o.quaternion.equals(h.q)) return false;
      const { x, y, z, r } = o.ball, X = eye.x - x, Y = eye.y - y, Z = eye.z - z; if (r > near * Math.hypot(X, Y, Z)) return false;
      const i = cell(X, Y, Z, file.N); return !(bits[i >> 3] >> (i & 7) & 1);
    },
  };
}
