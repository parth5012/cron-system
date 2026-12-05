// Executes the pure functions from static/prompt-library/index.html and
// asserts the copy invariant: the clipboard text is fully substituted, never
// raw {{variables}}, and variable extraction is unique and ordered.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const html = readFileSync(join(here, '..', 'static', 'prompt-library', 'index.html'), 'utf8');

function extractFunction(name) {
  const start = html.indexOf(`function ${name}(`);
  if (start === -1) throw new Error(`function ${name} not found`);
  let depth = 0;
  let seenBrace = false;
  for (let i = start; i < html.length; i += 1) {
    const ch = html[i];
    if (ch === '{') { depth += 1; seenBrace = true; }
    if (ch === '}') {
      depth -= 1;
      if (seenBrace && depth === 0) return html.slice(start, i + 1);
    }
  }
  throw new Error(`unbalanced function ${name}`);
}

const source = `${extractFunction('extractVars')}\n${extractFunction('substitute')}\nexport { extractVars, substitute };`;
const mod = await import(`data:text/javascript,${encodeURIComponent(source)}`);
const { extractVars, substitute } = mod;

const cases = [];
function eq(actual, expected, label) {
  cases.push({ label, actual, expected, pass: JSON.stringify(actual) === JSON.stringify(expected) });
}

eq(extractVars('Hi {{name}}, at {{company}}'), ['name', 'company'], 'extracts in order');
eq(extractVars('{{a}} {{a}} {{b}}'), ['a', 'b'], 'unique variables');
eq(extractVars('no vars'), [], 'no variables');
eq(substitute('Hi {{name}}', { name: 'Ada' }), 'Hi Ada', 'substitutes');
eq(substitute('Hi {{ name }}', { name: 'Ada' }), 'Hi Ada', 'tolerates spaces');
eq(substitute('{{a}} and {{b}}', { a: '1', b: '2' }), '1 and 2', 'multiple');
eq(substitute('Hi {{name}}', {}), 'Hi {{name}}', 'unfilled stays visible');
eq(substitute('Hi {{name}}', { name: '' }), 'Hi {{name}}', 'empty stays visible');

const failed = cases.filter((c) => !c.pass);
for (const c of cases) {
  console.log(`${c.pass ? 'ok' : 'FAIL'} ${c.label}: ${JSON.stringify(c.actual)}`);
}
if (failed.length) {
  console.error(`${failed.length} failed`);
  process.exit(1);
}
console.log('all prompt-library JS checks passed');
