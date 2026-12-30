// The CLI runs exactly the same simulation and detector as the offline page.
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
function engine() {
  const files = [
    'fixtures',
    'categories',
    'scenarios',
    'records',
    'reconcile',
    'validate',
    'services',
    'generate',
  ];
  const code = files.map((f) => fs.readFileSync(path.join(__dirname, 'src', f + '.js'), 'utf8')).join('\n;\n');
  return vm.runInNewContext(
    code +
      '\n;({services, active, choices, factorPoint, recipeDefaults, generateSession, validateRecipe, validatePack, examplePack, makeCase, evaluate, cutTime, exampleDate, addAudit, scenarioIndex, primaryKey, summarize, serviceQuotas, laneKeys, plansFor})'
  );
}
module.exports = engine;
if (require.main === module) {
  const args = process.argv.slice(2);
  const { generateSession, recipeDefaults } = engine();
  const data =
    args[0] && !args[0].startsWith('--') ? JSON.parse(fs.readFileSync(args[0], 'utf8')) : recipeDefaults();
  const run = generateSession(data);
  const out = args.includes('--data')
    ? run.pack
    : args.includes('--truth')
      ? run.rows.map((r, i) => ({ ...r, id: run.pack.days[0].records[i].id }))
      : args.includes('--recipe')
        ? run.recipe
        : { recipe: run.recipe, stats: run.stats, laneCounts: run.laneCounts, summary: run.summary };
  process.stdout.write(JSON.stringify(out, null, args.includes('--data') ? 0 : 2) + '\n');
}
