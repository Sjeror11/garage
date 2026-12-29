// The box with the frame rate, on the test page only. `screen`: how many pictures a second the browser allows at most, measured while the car rests.
// A tap measures how long one picture really takes, graphics chip included, which the frame rate can't show once it reaches that limit
export function speed(place, viewer) {
  const b = document.createElement('button'); b.id = 'speed'; place.append(b); let last = 0, gaps = [], real = 'tap to measure';
  const show = () => { const d = viewer(), beat = d.beat(); b.textContent = `${gaps.length ? Math.round(1000 * gaps.length / gaps.reduce((a, g) => a + g)) : 0} fps\nscreen ${beat ? Math.round(1 / beat) : '?'}\n${d.renderer.info.render.calls} draws\n${real}`; };
  b.addEventListener('click', () => {
    const d = viewer(), { camera, controls, renderer } = d, gl = renderer.getContext(), one = new Uint8Array(4), home = camera.position.clone(), times = [], start = performance.now();
    for (let i = 0; i < 24 && (i < 3 || performance.now() - start < 1500); i++) {
      const a = i < 12 ? .02 : -.02, v = camera.position.sub(controls.target), { x, z } = v; v.x = x * Math.cos(a) + z * Math.sin(a); v.z = z * Math.cos(a) - x * Math.sin(a); camera.position.add(controls.target);
      const t = performance.now(); d.draw(t / 1000, false); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, one); times.push(performance.now() - t);
    }
    camera.position.copy(home); real = `${times.sort((a, c) => a - c)[times.length >> 1].toFixed(1)} ms a picture`; show();
  });
  setInterval(() => { if (viewer()?.beat) show(); }, 1000);
  return () => { const now = performance.now(); if (now - last < 500) gaps = [...gaps.slice(-29), now - last]; last = now; };
}
