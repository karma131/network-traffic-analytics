// Render every model/split, including responses from a server started before upgrade.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '..');
const source = fs.readFileSync(path.join(root, 'dashboard/app.js'), 'utf8');
const registry = JSON.parse(fs.readFileSync(path.join(root, 'attack_detection/registry.json'), 'utf8'));
const context = {
  S: {models: {...registry, per_attack: [], confusion: [], test_rows: {random_stratified: 451825, time_based: 812047}}},
  COLORS: {blue: 'blue', attack: 'red'},
  num: n => Number(n).toLocaleString('en-US'), pct: n => String(n), esc: String,
  segment: () => '', heading: () => '', badge: () => '', tip: () => '',
};
vm.createContext(context);
vm.runInContext(source.slice(source.indexOf('function modelScope('), source.indexOf('function quality(')), context);
for (const legacy of [false, true]) {
  if (legacy) {
    delete context.S.models.dataset;
    delete context.S.models.test_rows;
  }
  for (const model of registry.models) {
    for (const split of ['both', 'random_stratified', 'time_based']) {
      context.S.model = model.model_name;
      context.S.split = split;
      const html = vm.runInContext('models()', context);
      assert.ok(html.includes(model.display_name));
      assert.ok(!html.includes('NaN'));
      assert.ok(html.includes(legacy ? 'Hãy dừng server' : '451,825'));
    }
  }
}
console.log('Model rendering passed: all models/splits, current and legacy metadata.');
