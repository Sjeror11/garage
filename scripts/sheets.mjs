// Pictures of the steps that look different after a change, 12 on a sheet, each with what the checks see wrong in it. No sheet: nothing looks different.
//   APP=$PWD node scripts/sheets.mjs FOLDER             the steps that differ from main, of every car
//   APP=$PWD [CAR=key] node scripts/sheets.mjs FOLDER JOB       every step of one job
import fs from 'fs'; import os from 'os'; import path from 'path'; import { execFileSync } from 'child_process'; import { start } from './serve.mjs';
const [out, job] = process.argv.slice(2), dir = process.env.APP, sh = (...a) => execFileSync(a[0], a.slice(1), { cwd: dir, encoding: 'utf8' }).trim();
const COLS = 3, ROWS = 4, WIDE = 520, TEXT = 48, SAMPLE = 12;
fs.mkdirSync(out, { recursive: true }); for (const f of fs.readdirSync(out)) if (/^sheet-.*\.jpg$/.test(f)) fs.unlinkSync(`${out}/${f}`);

const open = async (car, some, commit) => { const o = await start(1280, 720, false, { dpr: .5, car, commit }); await o.g.evaluate(async some => { window.inPage = await import('/scripts/in-page.js'); await inPage.all(); window.allSteps = await inPage.steps(some); }, some); return o; };
// what every step shows, as short numbers. In short calls, because one long one would run into the browser's time limit
const prints = async ({ g }) => { const n = await g.evaluate('allSteps.length'), L = []; for (let i = 0; i < n; i += 50) L.push(...await g.evaluate(async i => { const L = []; for (const e of allSteps.slice(i, i + 50)) { await e.open(); L.push(inPage.print(e.s)); } return L; }, i)); return L; };

// the jobs whose data has changed in more than words, told from the files alone. null: any job of the car can look different
const WORDS = new Set(['do', 'specs', 'stuck', 'tools', 'name', 'number', 'ask', 'safety', 'supplies', 'related']), bare = x => JSON.stringify(x, (k, v) => WORDS.has(k) ? undefined : k === 'answers' ? v.map(a => a[1]) : typeof v === 'function' ? String(v) : v);
async function changed(car, base) {
  if (code || sh('git', 'diff', '--name-only', base, '--', `cars/${car}/model`)) return null;
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'sheets-')); execFileSync('sh', ['-c', `git archive ${base} $(git ls-tree -r --name-only ${base} cars | grep "[.]js$") | tar -x -C ${tmp}`], { cwd: dir });
  const [now, was] = await Promise.all([dir, tmp].map(async top => { const get = f => import(`${top}/cars/${car}/data/${f}.js`), all = {}; for (const f of ['parts', 'fitted', 'areas', 'groups', 'sets', 'car']) all[f] = bare({ ...await get(f) });
    const [J, C, R] = (await Promise.all(['jobs', 'checks', 'procedures'].map(get))).map(m => m.default), jobs = {};
    for (const j in J) { const own = JSON.stringify([J[j], C[j]]); jobs[j] = bare([J[j], C[j], Object.keys(R).filter(r => own.includes(`"${r}"`)).map(r => R[r])]); } return { all: JSON.stringify(all), jobs }; }));
  fs.rmSync(tmp, { recursive: true }); return now.all === was.all ? Object.keys(now.jobs).filter(j => now.jobs[j] !== was.jobs[j]) : null;
}

async function look(car, base) {
  const some = job || base && await changed(car, base); if (some && !some.length) return console.log(`${car}: only words have changed, no pictures to look at`);
  const [now, was] = await Promise.all([open(car, some), base && open(car, some, base)].filter(Boolean).map(async p => { const o = await p; return { ...o, prints: base ? await prints(o) : null }; }));
  await was?.end(); const { g, end } = now, before = new Set(was?.prints);
  // a step that several jobs share is shown once, and the passenger's side only if the driver's looks as before
  const todo = await g.evaluate(news => { const L = allSteps.map((e, i) => ({ i, key: e.key, side: e.side })).filter(e => !news || news[e.i]), seen = new Set(); return L.sort((a, b) => (a.side > b.side) - (a.side < b.side)).filter(e => !seen.has(e.key) && seen.add(e.key)).map(e => e.i).sort((a, b) => a - b); }, was ? now.prints.map(p => !before.has(p)) : null);
  const total = await g.evaluate('allSteps.length'); let list = todo; if (!total) { console.log(`${car}: no steps yet`); return end(); }
  if (base && !todo.length && code) { list = Array.from({ length: Math.min(SAMPLE, total) }, (_, i) => Math.floor(i * total / SAMPLE)); console.log(`${car}: every step shows the same parts from the same place, but the app's code has changed: ${list.length} steps from all over`); }
  else console.log(`${car}: ${todo.length} of ${total} steps to look at`);
  for (let k = 0; k < list.length; k += COLS * ROWS) {
    const { url, notes } = await g.evaluate(async (list, COLS, ROWS, WIDE, TEXT) => {
      const D = garage.debug, v = D.renderer.domElement, c = document.createElement('canvas'), x = c.getContext('2d'), notes = []; let high = 0;
      for (const [n, i] of list.entries()) {
        const e = allSteps[i]; await e.open(); const saw = inPage.sight(e.s), flew = inPage.flight(e.s), why = [saw?.why, flew?.why].filter(Boolean).join(', '); if (why) notes.push(`${e.name}: ${why}`);
        inPage.drawing(true); D.set(flew?.when ?? 2); inPage.drawing(false);
        if (!n) { high = Math.round(WIDE * v.height / v.width) + TEXT; c.width = COLS * WIDE; c.height = Math.ceil(list.length / COLS) * high; x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); }
        const X = n % COLS * WIDE, Y = Math.floor(n / COLS) * high, write = (t, y, color) => { x.fillStyle = color; x.fillText(t, X + 4, Y + y, WIDE - 8); };
        x.fillStyle = '#e8eaee'; x.fillRect(X + 2, Y + TEXT - 2, WIDE - 4, high - TEXT); x.drawImage(v, X + 2, Y + TEXT - 2, WIDE - 4, high - TEXT);
        x.font = '15px sans-serif'; write(e.s.do.length > 74 ? e.s.do.slice(0, 72) + '…' : e.s.do, 17, '#000'); x.font = '13px sans-serif'; write(why ? `${e.name}: ${why.toUpperCase()}` : e.name, 36, why ? '#c00' : '#555');
      }
      return { url: c.toDataURL('image/jpeg', .85), notes };
    }, list.slice(k, k + COLS * ROWS), COLS, ROWS, WIDE, TEXT);
    const f = `${out}/sheet-${car}-${k / COLS / ROWS + 1}.jpg`; fs.writeFileSync(f, Buffer.from(url.split(',')[1], 'base64')); console.log(f); for (const n of notes) console.log('- ' + n);
  }
  await end();
}

let code = false;
if (job) await look(process.env.CAR || (await import(dir + '/cars/index.js')).default[0].id);
else {
  const base = sh('git', 'merge-base', 'origin/main', 'HEAD'); code = !!sh('git', 'diff', '--name-only', base, '--', 'js', 'lib', 'index.html', 'app.css');
  const cars = sh('git', 'diff', '--name-only', base, '--') + sh('git', 'ls-files', '-o', '--exclude-standard') ? JSON.parse(sh('python3', '-c', 'import json, update; print(json.dumps(update.cars_to_check()))')) : [], old = sh('git', 'ls-tree', '--name-only', base, 'cars/').split('\n');
  if (!cars.length) console.log('nothing looks different: no pictures to look at');
  for (const car of cars) await look(car, old.includes('cars/' + car) && base);
}
