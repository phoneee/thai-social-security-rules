// Standalone, dependency-free build. No remote resources are downloaded.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const read = (name) => fs.readFileSync(path.join(__dirname, 'src', name), 'utf8');
const scripts = [
  'fixtures',
  'categories',
  'scenarios',
  'navigation',
  'criteria',
  'records',
  'channels',
  'validate',
  'reconcile',
  'workflow',
  'dashboard',
  'requirements',
  'adapter',
  'evidence',
  'metrics',
  'lineage',
  'services',
  'generate',
  'simulation-ui',
  'start',
];
function build(book = JSON.parse(read('sources.json'))) {
  const data =
    'const sourceBook=' + JSON.stringify({ ...book, photos: undefined }).replaceAll('<', '\\u003c') + ';\n';
  const js = data + scripts.map((name) => '\n// ' + name + '.js\n' + read(name + '.js')).join('\n;\n');
  new vm.Script(js);
  if (/<\/script/i.test(js)) throw Error('Unexpected inline script terminator');
  const css = read('style.css') + read('simulation.css');
  return read('shell.html')
    .replace('<!--PROGRAM-->', () => js)
    .replace('<!--STYLES-->', () => css)
    .replace(/<!--PHOTO(\d+)-->/g, (_, i) => book.photos[i] || '');
}
if (require.main === module) {
  const target = path.resolve(__dirname, 'CARE-Transition-Monitor.html');
  const html = build();
  if (process.argv.includes('--check')) {
    if (fs.readFileSync(target, 'utf8') !== html) throw Error('Rebuild with node build.cjs');
  } else fs.writeFileSync(target, html);
}
module.exports = build;
