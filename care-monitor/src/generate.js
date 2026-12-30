// Deterministic simulation, version care-seed/1. Only synthetic fixtures enter this module.
const laneKeys = Object.keys(laneLabels);
function validateRecipe(input) {
  const inRange = (n, max) => Number.isInteger(n) && n >= 0 && n <= max;
  if (
    !input ||
    input.schema !== 'care-seed/1' ||
    !inRange(input.seed, 4294967295) ||
    !inRange(input.size, 3000) ||
    !input.size ||
    Object.keys(input).some((k) => !Object.hasOwn(recipeDefaults(), k))
  )
    throw Error('ระบุ Seed จำนวนเต็ม 0–4294967295 และจำนวน 1–3000');
  for (const key of ['shares', 'rates', 'weights']) {
    const a = input[key];
    if (
      !Array.isArray(a) ||
      a.length !== (key === 'weights' ? laneKeys.length : services.length) ||
      !a.every((n) => inRange(n, 100))
    )
      throw Error('สัดส่วนและน้ำหนักต้องเป็นจำนวนเต็ม 0–100');
  }
  if (!sum(input.shares)) throw Error('ต้องให้น้ำหนักอย่างน้อยหนึ่งบริการ');
  return copyOf(input);
}
// Mulberry32 is used for scenario replay only.
function randomStream(seed) {
  let x = seed >>> 0;
  return function () {
    x = (x + 0x6d2b79f5) >>> 0;
    let t = Math.imul(x ^ (x >>> 15), 1 | x);
    t ^= t + Math.imul(t ^ (t >>> 7), 61 | t);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function shuffle(a, rng) {
  for (let i = a.length - 1; i > 0; i--) {
    let j = Math.floor(rng() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
// Largest remainders with stable service ID order for ties.
function splitQuota(n, weights) {
  if (n === 0) return weights.map(() => 0);
  const total = sum(weights);
  if (!total) throw Error('ไม่มีน้ำหนักที่จัดสรรได้');
  const result = weights.map((x) => Math.floor((n * x) / total));
  const keys = weights
    .map((_, i) => i)
    .sort((i, j) => ((n * weights[j]) % total) - ((n * weights[i]) % total) || i - j);
  for (let i = 0, left = n - sum(result); i < left; i++) result[keys[i]]++;
  return result;
}
function plansFor(service) {
  const options = Object.fromEntries(laneKeys.map((k) => [k, []]));
  for (const number of service.cases) {
    if (number === 26) continue;
    let i = number - 1;
    for (let k of choices(i)) if (k !== 'ok') options[factorPoint(i, k)].push({ i, k });
    for (let audit of service.audit) {
      if (audit === 3 && number !== 10) continue;
      if ([5, 7].includes(audit) && [10, 12, 24].includes(number)) continue;
      options.base.push({ i, k: 'ok', audit: audit - 1 });
    }
  }
  return options;
}
function serviceQuotas(recipe) {
  const counts = splitQuota(recipe.size, recipe.shares);
  const products = counts.map((n, i) => n * recipe.rates[i]);
  const errors = products.map((x) => Math.floor(x / 100));
  const priority = products.map((_, i) => i).sort((i, j) => (products[j] % 100) - (products[i] % 100) || i - j);
  for (let i = 0, left = Math.round(sum(products) / 100) - sum(errors); i < left; i++) errors[priority[i]]++;
  return counts.map((n, i) => ({ n, bad: errors[i] }));
}
function generateSession(input) {
  const recipe = validateRecipe(input),
    quota = serviceQuotas(recipe);
  const rows = [],
    stats = [],
    laneCounts = laneKeys.map(() => 0);
  for (const [j, service] of services.entries()) {
    let { n, bad } = quota[j];
    const rng = randomStream(recipe.seed ^ Math.imul(j + 1, 0x9e3779b9));
    const options = plansFor(service);
    let weights = laneKeys.map((k, i) => (options[k].length ? recipe.weights[i] : 0));
    if (bad && !sum(weights))
      throw Error(
        'ไม่มีจุดที่จำลองผิดได้ในบริการ “' +
          service.name +
          '” กรุณาเลือกน้ำหนักที่ใช้ได้ หรือลดอัตราผิดของบริการนี้เป็น 0'
      );
    if (!sum(weights)) weights = laneKeys.map((k) => Number(options[k].length > 0));
    const eligible = service.cases.filter((k) => k !== 26);
    const lanes = shuffle(
      splitQuota(bad, weights).flatMap((v, i) => Array(v).fill(i)),
      rng
    );
    // Allocate one fault per selected person, then shuffle the service cohort.
    const slots = Array.from({ length: n }, (_, q) => {
      if (q >= bad) return { i: eligible[Math.floor(rng() * eligible.length)] - 1, k: 'ok', lane: 'control' };
      const target = lanes[q],
        lane = laneKeys[target],
        pool = options[lane];
      laneCounts[target]++;
      return { ...pool[Math.floor(rng() * pool.length)], lane };
    });
    rows.push(...shuffle(slots, rng).map((t) => ({ ...t, service: j })));
    stats.push({ n, bad, hit: 0, miss: 0, extra: 0, hold: 0 });
  }
  const date = exampleDate,
    asOf = cutTime(date);
  shuffle(rows, randomStream(recipe.seed ^ 0x41c64e6d));
  const records = rows.map(({ i, k, audit, lane, service }, at) => {
    let r = makeCase(i, k, at + 1, date);
    if (audit != null) addAudit(r, audit, true);
    const owner = lane === 'control' ? ([5, 7].includes(i) ? 'bank' : null) : lane;
    if (owner)
      r.work = {
        owner,
        ticket: 'SIM-' + (at + 1),
        openedAt: date + 'T09:00:00+07:00',
        dueAt: date + 'T18:00:00+07:00',
      };
    labRows.set(r, { i, k });
    return r;
  });
  const pack = validatePack({
    schema: 'care-monitor/1',
    nature: 'demo',
    days: [{ date, asOf, batch: 'SEED-' + recipe.seed, total: records.length, records }],
  });
  const observed = records.map((r) => evaluate(r, asOf));
  // Ground truth is separate from the detector input. Count silent and misrouted failures.
  observed.forEach((z, i) => {
    const plan = rows[i],
      g = stats[plan.service];
    if (plan.lane === 'control') {
      if (z.trigger) g.extra++;
      else if (z.phase === 'wait') g.hold++;
    } else if (z.trigger && z.lead === plan.lane) g.hit++;
    else g.miss++;
  });
  return { recipe, pack, stats, rows, laneCounts, injected: sum(laneCounts), summary: summarize(observed) };
}
