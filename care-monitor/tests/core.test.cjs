const { test } = require('node:test');
const assert = require('node:assert/strict');
const engine = require('../cli.cjs')();
const build = require('../build.cjs');
const {
  active,
  choices,
  factorPoint,
  makeCase,
  evaluate,
  exampleDate,
  cutTime,
  recipeDefaults,
  generateSession,
  services,
  validatePack,
  examplePack,
  summarize,
  primaryKey,
  scenarioIndex,
} = engine;
const copy = (r) => JSON.parse(JSON.stringify(r));
const detect = (r) => evaluate(r, cutTime(exampleDate));
test('one service per profile, one observable payload per pair, references do not mutate', () => {
  const ids = services.flatMap((s) => s.cases).sort((a, b) => a - b);
  assert.equal(JSON.stringify(ids), JSON.stringify(active.map((i) => i + 1)));
  const distinct = new Set();
  let cases = 0,
    errors = 0;
  for (const i of active) {
    const good = makeCase(i, 'ok', 1, exampleDate);
    for (const k of choices(i)) {
      const row = makeCase(i, k, 1, exampleDate);
      const z = detect(row);
      assert.equal(z.trigger, k !== 'ok', i + ' ' + k);
      if (k !== 'ok') {
        assert.equal(z.lead, factorPoint(i, k), i + ' ' + k);
        errors++;
      }
      assert.deepEqual(row.right, good.right);
      assert.deepEqual(row.expected, good.expected);
      delete row.scenario;
      distinct.add(JSON.stringify(row));
      cases++;
    }
  }
  assert.equal(cases, 186);
  assert.equal(errors, 162);
  assert.equal(distinct.size, cases);
});
test('replay including exact cohort sizes and totals', () => {
  const cfg = recipeDefaults(),
    sim = generateSession(cfg),
    again = generateSession(copy(cfg));
  assert.equal(JSON.stringify(sim.pack), JSON.stringify(again.pack));
  assert.equal(sim.injected, 97);
  assert.equal(sim.summary.alerts, 97);
  assert(sim.stats.every((g) => !g.extra && !g.miss));
  assert.notEqual(
    JSON.stringify(sim.pack.days[0].records),
    JSON.stringify(generateSession({ ...cfg, seed: 1 }).pack.days[0].records)
  );
  assert.equal(
    sim.pack.days[0].records.some((r) => 'lane' in r || 'fault' in r),
    false
  );
});
test('quota boundaries, repeatability and 0% / 100% runs', () => {
  for (const size of [1, 7, 313, 3000]) {
    for (const rate of [0, 10, 100]) {
      const r = recipeDefaults();
      r.rates.fill(rate);
      r.size = size;
      r.seed = 0;
      const run = generateSession(r),
        a = run.summary;
      assert.equal(run.injected, Math.round((rate * size) / 100));
      assert.equal(a.total, size);
      assert.equal(a.alerts, run.injected);
      assert.equal(a.open + a.passed + a.fixed, size);
      assert(run.stats.every((g) => !g.extra && !g.miss));
    }
  }
});
test('only compatible fault lanes, reject invalid weights and malformed recipes', () => {
  const cfg = recipeDefaults();
  cfg.rates.fill(100);
  cfg.shares.fill(0);
  cfg.shares[3] = 1;
  cfg.weights.fill(0);
  cfg.weights[6] = 100;
  cfg.size = 17;
  let x = generateSession(cfg);
  assert(x.rows.every((t) => t.lane === 'ledger' && t.k === 'callback'));
  assert.equal(x.summary.gross, 0);
  cfg.shares[0] = 1;
  assert.throws(() => generateSession(cfg));
  for (const patch of [
    { size: 3001 },
    { size: 0 },
    { seed: -1 },
    { seed: 1.25 },
    { rates: [1] },
    { shares: Array(6).fill(0) },
    { schema: 'other' },
    { script: 'oops' },
  ])
    assert.throws(() => generateSession({ ...recipeDefaults(), ...patch }));
});
test('all three daily matrices partition every record and retain secondary symptoms', () => {
  for (const d of examplePack().days) {
    const rows = d.records.map((r) => evaluate(r, d.asOf));
    let counts = new Map();
    for (const z of rows) {
      const key = scenarioIndex(z) + '/' + primaryKey(z);
      assert(!key.includes('undefined'));
      counts.set(key, (counts.get(key) || 0) + 1);
    }
    assert.equal(
      [...counts.values()].reduce((a, b) => a + b, 0),
      d.total
    );
    assert.equal(summarize(rows).people, d.total - 1);
    assert(rows.some((z) => z.tags.includes('A7') && z.tags.includes('bank') && primaryKey(z) === 'A7'));
  }
});
test('distinguish settlement, duplicate confirmation, incomplete bank proof and wrong destination', () => {
  for (const [key, out] of [
    ['bank', -20000],
    ['round', -1],
    ['bankplus', 20000],
    ['callback', 0],
    ['duplicate', null],
    ['unknown', null],
    ['dest', null],
    ['lost', null],
    ['twice', 320000],
  ]) {
    assert.equal(detect(makeCase(6, key, 1, exampleDate)).money, out, key);
  }
  let r = makeCase(6, 'ok', 1, exampleDate);
  delete r.proof.right;
  assert.equal(scenarioIndex(detect(r)), 'other');
  assert.equal(detect(r).money, null);
  assert.equal(summarize([detect(r)]).people, 0);
  const a = detect(makeCase(6, 'bank', 1, exampleDate)),
    b = detect(makeCase(6, 'bankplus', 2, exampleDate)),
    s = summarize([a, b]);
  assert.equal(s.net, 0);
  assert.equal(s.gross, 40000);
});
test('reject duplicated people and checks and disallow raw identity fields', () => {
  for (const change of [
    (d) => (d.records[0].right.person = d.records[1].right.person),
    (d) => (d.records[0].citizenId = 'sensitive'),
    (d) => (d.records[0].right.person = 'P-' + '1'.repeat(13)),
    (d) => {
      const r = d.records[0];
      engine.addAudit(r, 1, true);
      engine.addAudit(r, 1, true);
    },
  ]) {
    const p = examplePack();
    change(p.days[0]);
    assert.throws(() => validatePack(p));
  }
});
test('portable public build uses only public links and no physical schema or source images', () => {
  const html = build();
  assert.doesNotMatch(
    html,
    /drive\.google|\/Users\/|\/private\/|data:image\/(?:png|jpeg);base64|[A-Z]{2,}_T[BRD]_[A-Z]|[a-z0-9]{13} · [01]\d/
  );
  assert.equal(
    html,
    require('node:fs').readFileSync(
      require('node:path').join(__dirname, '../CARE-Transition-Monitor.html'),
      'utf8'
    )
  );
});
