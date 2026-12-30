const { test } = require('node:test');
const assert = require('node:assert/strict');
const { JSDOM, VirtualConsole } = require('jsdom');
const build = require('../build.cjs');
function start(t) {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (error) => errors.push(error));
  const w = new JSDOM(build(), {
    url: 'https://example.test/monitor',
    runScripts: 'dangerously',
    virtualConsole: vc,
  }).window;
  w.scrollTo = () => {};
  t.after(() => {
    w.close();
    assert.deepEqual(errors, []);
  });
  const q = (s) => w.document.querySelector(s);
  const click = (s) => {
    const e = q(s);
    assert(e, s);
    e.click();
  };
  const change = (s, v) => {
    let el = q(s);
    el.value = v;
    el.dispatchEvent(new w.Event('change', { bubbles: true }));
  };
  return { w, click, change, q, ev: (code) => w.eval(code) };
}
test('edit, replay, move from workflow to cohort and inspect evidence', (t) => {
  const { w, q, click, change, ev } = start(t);
  click('[data-tab=simulate]');
  for (let i = 0; i < 6; i++) {
    click('#simulate [data-service="' + i + '"]');
    assert(q('#routeView .resultFork'));
    assert(q('#routeView .badNode'));
  }
  change('#seedSize', '150');
  change('#seedNumber', '77');
  click('[data-rate="10"]');
  click('[data-sim=run]');
  assert.equal(ev('seedSession.injected'), 15);
  assert.equal(ev('seedSession.recipe.seed'), 77);
  const snapshot = ev('JSON.stringify(seedSession.pack)');
  click('[data-sim=run]');
  assert.equal(ev('JSON.stringify(seedSession.pack)'), snapshot);
  click('[data-sim=daily]');
  click('[data-d=grid]');
  let sum = Array.from(w.document.querySelectorAll('[data-cell]')).reduce((n, e) => n + Number(e.textContent), 0);
  assert.equal(sum, 150);
  const n = +q('[data-cell]').textContent;
  click('[data-cell]');
  assert.equal(w.frame().length, n);
  click('[data-d=trace]');
  assert.equal(q('.metTbl tbody').children.length, ev('metrics.length'));
  change('#chooseMetric', 'total');
  click('[data-examine]');
  assert(q('#selItem .workflow'));
  click('[data-sim=reset]');
  assert.equal(w.getRows().length, 70);
});
test('67 metric definitions and detailed source links render', (t) => {
  const { w, ev, click, change, q } = start(t);
  click('[data-tab=lineage]');
  let metrics = ev('metrics');
  assert.equal(metrics.length, 67);
  for (const m of metrics) {
    change('#chooseMetric', m.id);
    assert(q('.valueRow').textContent.includes(m.title));
    assert.doesNotMatch(q('#lineage').textContent, /undefined|NaN/);
  }
  assert.equal(w.traceCSV().length, 306);
});
test('mock GET, preserve last successful data on failure and keep synthetic data separate', async (t) => {
  const { w, ev, click, q } = start(t);
  const p = ev('copyOf(sample)');
  p.days = p.days.slice(-1);
  p.nature = 'uat';
  p.days[0].batch = 'MOCK-DAY';
  let calls = [];
  w.fetch = async (url, settings) => {
    calls.push([url, settings]);
    return new Response(JSON.stringify(p), { headers: { 'Content-Type': 'application/json' } });
  };
  click('[data-tab=connect]');
  q('#reqDate').value = p.days[0].date;
  await w.readRemote();
  assert.equal(calls[0][0], '/api/care/monitor?date=2027-09-03');
  assert.equal(calls[0][1].credentials, 'same-origin');
  assert(q('[data-tab=simulate]').hidden);
  assert(q('#daily').textContent.includes('MOCK-DAY'));
  w.fetch = async () => {
    throw Error('mock outage');
  };
  await w.readRemote(true);
  assert(q('#daily').textContent.includes('MOCK-DAY'));
  assert(ev('stale'));
  click('[data-tab=connect]');
  click('[data-io=drop]');
  assert(!w.document.documentElement.outerHTML.includes('MOCK-DAY'));
});
test('all seven audit details retain the owner and public reference pages', (t) => {
  const { w, click, q } = start(t);
  for (let i = 1; i <= 7; i++) {
    const text = w.auditBook({ code: 'A' + i });
    assert.doesNotMatch(text, /undefined|NaN/);
    assert.match(text, /MA Core หน้า \d/);
  }
  click('[data-d=grid]');
  click('[data-col=A7]');
  assert.doesNotMatch(q('#selItem').textContent, /undefined|NaN/);
});
