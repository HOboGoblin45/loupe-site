// The two pages a friend opens without the app: /ask/ and /match/.
//
//   node tools/test_together_pages.js
//
// Checks the page heads and standing copy rules, then runs the pure rules lifted
// from together/together.js. Those rules exist a second time in the app
// (src/lib/together.ts), so the cases here match that file's tests.

const assert = require('assert');
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const read = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');
const t = require('../together/together.js');

const BANNED = /\b(a\.?i\.?|algorithms?|recommend\w*|personali[sz]\w*)\b/i;
const js = read('together/together.js');
const css = read('together/together.css');

for (const page of ['ask', 'match']) {
  const html = read(`${page}/index.html`);
  assert(html.includes('content="app-id=6781137336"'), `${page}: Smart App Banner`);
  assert(html.includes('<meta name="referrer" content="no-referrer">'), `${page}: the code must not leak in a referrer`);
  assert(html.includes('<meta name="robots" content="noindex">'), `${page}: noindex`);
  assert(html.includes('og:image'), `${page}: og:image`);
  assert(html.includes('https://apps.apple.com/app/id6781137336'), `${page}: App Store link`);
  assert(html.includes(`data-page="${page}"`), `${page}: tells together.js which page it is`);
  assert(!BANNED.test(html), `${page}: banned word`);
  assert(!html.includes('\u2014'), `${page}: em dash`);
}
assert(!BANNED.test(js) && !js.includes('\u2014'), 'together.js: copy rules');
assert(!/gradient\s*\(/i.test(css), 'together.css: flat colours only');
assert(!/innerHTML|insertAdjacentHTML|document\.write/.test(js), 'together.js: server text must never become HTML');

assert.strictEqual(t.readCode('?c=abcdef012345'), 'abcdef012345');
assert.strictEqual(t.readCode('?x=1&c=abcdef012345&utm=a'), 'abcdef012345');
assert.strictEqual(t.readCode('?c=short'), null);
assert.strictEqual(t.readCode('?c=abcdef0123456'), null);
assert.strictEqual(t.readCode(''), null);

const two = [{ brand: 'Gimaguas' }, { brand: 'Paloma Wool' }];
assert.strictEqual(t.verdict({}, 0, two), 'No votes yet');
assert.strictEqual(t.verdict({ 0: 1, 1: 3 }, 4, two), 'Paloma Wool is winning');
assert.strictEqual(t.verdict({ 0: 2, 1: 2 }, 4, two), 'It is a tie');
assert.strictEqual(t.verdict({ '-1': 3, 1: 1 }, 4, two), 'Friends say none of these');
assert.strictEqual(t.verdict({ 1: 3, 0: 1 }, 4, [{}]), '3 of 4 say get it');
assert.strictEqual(t.verdict({ 1: 1, 0: 3 }, 4, [{}]), '3 of 4 say skip it');
assert.strictEqual(t.verdict({ 1: 2, 0: 2 }, 4, [{}]), 'Split down the middle');

assert.strictEqual(t.maskFrom([true, false, true]), 5);
assert(t.likedAt(5, 0) && !t.likedAt(5, 1) && t.likedAt(5, 2));
assert.deepStrictEqual([12, 8, 6, 2].map((n) => t.matchTitle(n, 12)),
  ['Style twins', 'Same wavelength', 'Good influences', 'Opposites attract']);
assert(t.votedFor(1, 1) && !t.votedFor(0, 1) && t.votedFor(0, 3) && !t.votedFor(-1, 3));
assert.strictEqual(t.percent(1, 3), 33);
assert.strictEqual(t.percent(0, 0), 0);
assert(/closed/.test(t.failure('closed')) && /connection/.test(t.failure('offline')));

console.log('PASS (ask and match pages)');
