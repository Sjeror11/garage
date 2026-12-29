// Is the highlighted part of every step really visible from the step's camera, and does nothing fly through the camera? Worked out with rays, nothing is drawn.
//   APP=app [CAR=key] node see.mjs [--job JOB] [--part K/N] [--all]        1280 x 720, like the pictures of sheets.mjs
// Listed are only the steps that need a look. --all also prints the good ones with their numbers.
import { start } from './serve.mjs';
const arg = n => { const i = process.argv.indexOf('--' + n); return i < 0 ? null : process.argv[i + 1]; }, [k, of] = (arg('part') || '0/1').split('/').map(Number);
const { g, end } = await start(1280, 720, false, { car: process.env.CAR || '' });
const R = await g.evaluate(async (only, k, of) => {
  const { all, steps, sight, flight } = await import('/scripts/in-page.js'), { default: P } = await import(`/${garage.at}data/parts.js`), out = []; await all(); const T = await steps(only);
  for (let x = k; x < T.length; x += of) { const { name, s, open } = T[x]; await open(); const r = sight(s), f = flight(s); out.push({ name, part: P[s.part]?.name || 'no part', ...r, why: [r?.why, f?.why].filter(Boolean).join(', ') }); if (x % 20 < of) await new Promise(r => setTimeout(r)); }
  return out;
}, arg('job'), k, of);
await end();
const bad = R.filter(r => r.why);
console.log(`${R.length} steps and checks: ${R.length - bad.length} good, ${bad.length} to look at`);
for (const r of process.argv.includes('--all') ? R : bad) console.log(`- ${r.name}: ${r.part}: ${r.why || (r.whole ? `good, ${r.area} pixels, ${Math.round(r.share * 100)} % clear` : 'good')}`);
