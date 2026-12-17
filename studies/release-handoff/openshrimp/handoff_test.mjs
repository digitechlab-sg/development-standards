// Five-step handoff test applied to a building-model review in the openshrimp.net app.
//
// Loads the verbatim excerpt in tested/review.js (the app's own review functions), records
// reviews of a synthetic drawing set, then changes one item at a time and reads whether each
// review still holds. The two gates follow the app's code, quoted in tested/PROVENANCE.md:
//   approved build   = sources reviewed AND levels reviewed
//   checked delivery = sources AND levels AND scope reviewed (other delivery checks not exercised)
// Two deliberately faulty checks are negative controls:
//   self      compares each review with its own stored copy, so it can never fail (the analogue of
//             taking every expected identifier from the report);
//   namesize  recognises source drawings by file name and size only, ignoring the digest; the levels
//             and scope reviews use the app's check. A partial, realistic fault.
//   levels    treats the levels review as always valid; the other two use the app's check. Because the
//             scope review also covers the levels, this fault is expected to be hidden in the delivery
//             sequence and visible only in the build column: the masking case.
//
// Usage: node handoff_test.mjs [--csv DIR] [--bundle FILE]
//   --bundle FILE  also confirm the excerpt occurs verbatim in a downloaded copy of the app.
// Exit 0 only if every expected result holds. Node.js 18 or later, standard library only.
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createHash, webcrypto } from 'node:crypto';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const EXCERPT_SHA256 = 'ae49050435bbd7157d1c7c59457f7a5331e9c1d3df2c62e328e3cf08a3aa01c9';
const arg = name => { const i = process.argv.indexOf(name); return i > 0 ? process.argv[i + 1] : null; };

const file = fs.readFileSync(path.join(HERE, 'tested', 'review.js'), 'utf8');
const m = file.match(/\/\/ --- BEGIN VERBATIM ---\n([\s\S]*)\/\/ --- END VERBATIM ---/);
if (!m) { console.error('Excerpt markers not found'); process.exit(2); }
const excerpt = m[1];
const digest = createHash('sha256').update(excerpt).digest('hex');
if (digest !== EXCERPT_SHA256) { console.error('Excerpt checksum differs: ' + digest); process.exit(2); }
console.log('Excerpt checksum OK (' + digest.slice(0, 16) + '...)');

const bundle = arg('--bundle');
if (bundle) {
  const app = fs.readFileSync(bundle, 'utf8');
  const missing = excerpt.trim().split('\n').filter(fn => !app.includes(fn));
  if (missing.length) { console.error('Not found verbatim in ' + bundle + ': ' + missing.length + ' function(s)'); process.exit(2); }
  console.log('Every excerpted function occurs verbatim in ' + path.basename(bundle));
}

// The app declares this in a shared var list; same value as in the app (see PROVENANCE.md).
const ctx = { crypto: webcrypto, TextEncoder, JSON, Date, Error, Array, Uint8Array, String };
vm.createContext(ctx);
vm.runInContext('var osPipeControl={busy:!1,paused:!1,cancelled:!1};\n' + excerpt, ctx, { filename: 'review.js' });
const { osPipeHash, osPipeReview, osPipeReviewed, osPipeCopy } = ctx;

// Synthetic drawing set: one drawing, two storeys, one wall. No project data.
const drawing = rev => `%PDF synthetic A-101 Ground floor plan, revision ${rev}\nwall W1 length 8.00 m\n`;
const job = { reviews: {}, sources: [], result: { proposals: {
  storeys: [{ name: '1ST', elevation_m: 0 }, { name: '2ND', elevation_m: 3.5 }],
  proposals: [{ id: 'W1', command: 'create_wall', storey: '1ST', args: { storey: '1ST', ifc_class: 'IfcWall', length_m: 8.0 } }] } } };
job.sources.push({ name: 'A-101_ground-floor.pdf', sha256: await osPipeHash(drawing('B')), bytes: drawing('B').length });
for (const s of ['sources', 'levels', 'scope']) osPipeReview(job, s, 'Synthetic reviewer', 'Checked against revision B');
const original = osPipeCopy({ sources: job.sources, proposals: job.result.proposals });

const SUBJECTS = ['sources', 'levels', 'scope'];
const checks = {
  app: s => osPipeReviewed(job, s),
  self: s => !!job.reviews[s] && job.reviews[s].basis === job.reviews[s].basis,
  namesize: s => {
    if (s !== 'sources') return osPipeReviewed(job, s);
    const key = L => JSON.stringify(L.map(f => [f.name, f.bytes]));
    return !!job.reviews.sources && key(JSON.parse(job.reviews.sources.basis)) === key(job.sources);
  },
  levels: s => s === 'levels' ? !!job.reviews.levels : osPipeReviewed(job, s),
};
const STEPS = [
  ['Original drawing set and model, as reviewed', () => {}],
  ['Drawing A-101 re-issued as revision C, same file name and size', async () => {
    job.sources[0].sha256 = await osPipeHash(drawing('C')); job.sources[0].bytes = drawing('C').length; }],
  ['Level 2ND moved from +3.50 m to +3.60 m', () => { job.result.proposals.storeys[1].elevation_m = 3.6; }],
  ['Wall W1 lengthened from 8.00 m to 8.20 m', () => { job.result.proposals.proposals[0].args.length_m = 8.2; }],
  ['Original restored', () => {}],
];
// The method fixes the delivery prediction in advance: (1,0,0,0,1). The per-review values and the
// build column were recorded from the first run of the app's code and are kept as regression
// expectations; they are observations, not predictions (scope covers the whole proposal set,
// levels included, and the build gate does not read the scope review).
const EXPECTED = [
  [1, 1, 1, 1, 1], [0, 1, 1, 0, 0], [1, 0, 0, 0, 0], [1, 1, 0, 1, 0], [1, 1, 1, 1, 1],
]; // sources, levels, scope, build, delivery

const rows = [];
let ok = true;
for (const [name, check] of Object.entries(checks)) {
  for (let i = 0; i < STEPS.length; i++) {
    job.sources = osPipeCopy(original.sources); job.result.proposals = osPipeCopy(original.proposals);
    await STEPS[i][1]();
    const [s, l, k] = SUBJECTS.map(x => check(x) ? 1 : 0);
    const row = { check: name, step: i + 1, change: STEPS[i][0], sources: s, levels: l, scope: k, build: s & l, delivery: s & l & k };
    rows.push(row);
    if (name === 'app') {
      const got = [s, l, k, row.build, row.delivery];
      if (got.join() !== EXPECTED[i].join()) { ok = false; console.log('UNEXPECTED step ' + (i + 1) + ': ' + got.join() + ' expected ' + EXPECTED[i].join()); }
    }
  }
}
// Controls self and namesize must be caught by the delivery sequence (differ from 1,0,0,0,1).
// Control levels is predicted to be masked in delivery and caught only in the build column.
const seq = (name, col = 'delivery') => rows.filter(r => r.check === name).map(r => r[col]).join('');
const controls = ['self', 'namesize', 'levels'].map(name => ({ name, seq: seq(name), caught: seq(name) !== '10001' }));
const masked = { delivery: seq('levels'), build: seq('levels', 'build'), appBuild: seq('app', 'build') };
const maskingAsPredicted = masked.delivery === '10001' && masked.build !== masked.appBuild;
if (!controls[0].caught || !controls[1].caught || !maskingAsPredicted) ok = false;

const pad = (x, n) => String(x).padEnd(n);
console.log('\n' + pad('check', 9) + pad('step', 5) + pad('change', 64) + 'src lev scp build deliver');
for (const r of rows) console.log(pad(r.check, 9) + pad(r.step, 5) + pad(r.change, 64) + [r.sources, r.levels, r.scope, r.build, r.delivery].map(v => pad(v, 4)).join(''));
console.log('\nApp check, delivery sequence: ' + seq('app').split('').join(','));
for (const c of controls) console.log('Control ' + c.name + ', delivery sequence: ' + c.seq.split('').join(',') + (c.caught ? '  (caught by the delivery sequence)' : '  (not caught by the delivery sequence)'));
console.log('Control levels, build sequence: ' + masked.build.split('').join(',') + ' vs app ' + masked.appBuild.split('').join(',') + (maskingAsPredicted ? '  (masked in delivery, caught in build, as predicted)' : '  (NOT as predicted)'));

const dir = arg('--csv');
if (dir) {
  fs.mkdirSync(dir, { recursive: true });
  const cols = ['check', 'step', 'change', 'sources', 'levels', 'scope', 'build', 'delivery'];
  fs.writeFileSync(path.join(dir, 'openshrimp-handoff.csv'), cols.join(',') + '\n' + rows.map(r => cols.map(c => /,/.test(r[c]) ? '"' + r[c] + '"' : r[c]).join(',')).join('\n') + '\n');
}
console.log('\nRESULT: ' + (ok ? 'all expectations hold' : 'EXPECTATIONS FAILED'));
process.exit(ok ? 0 : 1);
