import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

test('generated timer follows elapsed time through throttling, pauses and mode changes', () => {
  const html = readFileSync(new URL('../docs/demo.html', import.meta.url), 'utf8');
  const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
  let now = 0;
  let tick;
  const elements = new Map();
  function element(id) {
    if (!elements.has(id)) {
      const classes = new Set();
      elements.set(id, {
        classes,
        classList: { toggle: (name, on) => on ? classes.add(name) : classes.delete(name) },
        addEventListener(type, fn) { this[type] = fn; },
      });
    }
    return elements.get(id);
  }
  const document = {
    ...element('document'), body: element('body'), getElementById: element,
    querySelectorAll: () => [], querySelector: element,
  };
  runInNewContext(script, {
    document, window: element('window'), performance: { now: () => now },
    setInterval(fn) { tick = fn; return 1; }, clearInterval() { tick = null; },
  });
  const timer = element('timer');
  const budget = element('timeBudget');
  assert.equal(budget.textContent, '剩余 05:00');
  element('toggleTimer').click();
  now = 270800;
  tick();
  assert.equal(timer.textContent, '04:30');
  assert.ok(timer.classes.has('amber'));
  element('toggleTimer').click();
  assert.equal(tick, null);
  now += 60000;
  document.visibilitychange();
  assert.equal(budget.textContent, '剩余 00:30');
  element('toggleMode').click();
  assert.equal(budget.textContent, '超时 01:30');
  assert.ok(timer.classes.has('red'));
  element('toggleTimer').click();
  now += 200;
  document.visibilitychange();
  assert.equal(timer.textContent, '04:31');
  element('resetTimer').click();
  assert.equal(budget.textContent, '剩余 03:00');
  assert.equal(timer.textContent, '00:00');
  assert.equal(timer.classes.size, 0);
  assert.equal(tick, null);
});
