// The pages TikTok and Instagram send people to after they connect or remove Loupe.
//
//   node tools/test_connect_pages.js

const assert = require('assert');
const fs = require('fs');
const path = require('path');
const read = (rel) => fs.readFileSync(path.join(__dirname, '..', rel), 'utf8');
const { appLink } = require('../connect/connect.js');

assert.strictEqual(appLink('?code=a%2Bb*c&state=s_1&scopes=video.publish'), 'loupe://connect?code=a%2Bb*c&state=s_1');
assert.strictEqual(appLink('?error=access_denied&state=s'), 'loupe://connect?state=s&error=access_denied');
assert.strictEqual(appLink(''), 'loupe://connect');
// Only these three names travel, and nothing in them can change where the link goes.
assert.strictEqual(appLink('?next=https://evil.test&code=x%26to%3Dy'), 'loupe://connect?code=x%26to%3Dy');

for (const page of ['connect/index.html', 'connect/deleted/index.html']) {
  const html = read(page);
  assert(html.includes('content="noindex"'), `${page}: noindex`);
  assert(!html.includes('\u2014'), `${page}: em dash`);
  assert(!/gradient\s*\(/i.test(html), `${page}: flat colours only`);
}
const connect = read('connect/index.html');
assert(connect.includes('content="no-referrer"'), 'the code must not leak in a referrer');
assert(!/(src|href)="https?:/.test(connect), 'nothing from another site may load beside the code');

for (const page of ['privacy.html', 'terms.html']) assert(/TikTok or Instagram/.test(read(page)), `${page}: says what connecting does`);
assert(!read('privacy.html').includes('social network connections'), 'privacy.html: no longer true');
for (const gone of ['at least 50 users', 'Settings → Privacy', 'plus 30 days after deletion', 'never included in any report']) assert(!read('privacy.html').includes(gone), `privacy.html promises what Loupe does not do: ${gone}`);
console.log('connect pages: ok');
