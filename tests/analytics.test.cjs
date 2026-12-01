'use strict';
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const { test } = require('node:test');
const source = fs.readFileSync(require('node:path').join(__dirname, '../analytics.js'), 'utf8');
function harness(options = {}) {
  const calls = [], forbiddenReads = [];
  const ctx = {
    URL, URLSearchParams, AbortSignal,
    location: { origin: 'https://mylisteningarchive.com', pathname: '/', search: '', ...options.location },
    navigator: { language: options.language || 'en-US' },
    screen: { width: 1280, height: 720, ...options.screen },
    document: new Proxy({}, { get(_, key) {
      if (key === 'referrer') return options.referrer || '';
      forbiddenReads.push('document.' + String(key)); throw Error('Forbidden DOM read');
    } }),
    fetch(url, init) { calls.push({ url, ...init, body: JSON.parse(init.body) });
      if (options.throwFetch) throw Error('synchronous failure');
      return options.reject ? Promise.reject(Error('network unavailable')) : Promise.resolve({ status: options.status || 200 });
    },
  };
  for (const key of ['indexedDB', 'localStorage', 'sessionStorage', 'PerformanceObserver', 'XMLHttpRequest']) {
    Object.defineProperty(ctx, key, { get() { forbiddenReads.push(key); throw Error('Forbidden storage/performance API'); } });
  }
  const context = vm.createContext(ctx);
  const code = options.asIs ? source : options.disabled ? source.replace('const ENABLED = true;', 'const ENABLED = false;') : source.replace('const ENABLED = false;', 'const ENABLED = true;');
  function run() { vm.runInContext(code, context); }
  run();return { calls, forbiddenReads, run };
}
function payload(h) { assert.equal(h.calls.length, 1); return h.calls[0].body.payload; }

test('saved gate matches selected ON/OFF candidate, with an explicit OFF control', () => {
  const expected = process.env.MLA_EXPECTED_GATE || 'on';assert(['on','off'].includes(expected));
  assert.equal((source.match(new RegExp('const ENABLED = ' + (expected === 'on' ? 'true' : 'false') + ';', 'g')) || []).length, 1);
  const actual = harness({ asIs: true });assert.equal(actual.calls.length, expected === 'on' ? 1 : 0);assert.deepEqual(actual.forbiddenReads, []);
  const h = harness({ disabled: true });assert.equal(h.calls.length, 0);assert.deepEqual(h.forbiddenReads, []);
});
test('only canonical HTTPS origin and app root can send', () => {
  for (const origin of ['http://mylisteningarchive.com', 'https://www.mylisteningarchive.com', 'https://deploy-preview.my-listening-archive.pages.dev', 'https://kochitaro.github.io', 'http://127.0.0.1:3000', 'https://mylisteningarchive.com.evil.test', 'https://mylisteningarchive.com:8443']) {
    assert.equal(harness({ location: { origin } }).calls.length, 0, origin);
  }
  for (const pathname of ['/privacy', '/privacy.html', '/terms', '/404.html', '/index.html', '/record/private']) assert.equal(harness({ location: { pathname } }).calls.length, 0);
});
test('strict payload and HTTP options; no record, DOM or storage reads', () => {
  const h = harness({ location: { search: '?q=PRIVATE_RECORD&recordId=PRIVATE_ID#private' } });
  const p = payload(h), c = h.calls[0];
  assert.deepEqual(Object.keys(p).sort(), ['hostname','language','referrer','screen','title','url','website']);
  assert.equal(p.url, '/');assert.equal(p.title, 'My Listening Archive');assert.equal(p.screen, '1280x720');
  assert.equal(c.url, 'https://gateway.umami.is/api/send');assert.equal(c.method, 'POST');
  assert.equal(c.credentials, 'omit');assert.equal(c.referrerPolicy, 'no-referrer');assert.equal(c.keepalive, true);
  assert.deepEqual(Object.keys(c.headers), ['Content-Type']);assert.equal(c.body.type, 'event');
  assert.deepEqual(h.forbiddenReads, []);assert(!JSON.stringify(c).includes('PRIVATE'));
});
test('only allowed UTM key/value pairs are rebuilt; encoded safe values canonicalize', () => {
  assert.equal(payload(harness({ location: { search: '?utm_source=%78&utm_medium=social&utm_campaign=launch&utm_term=PRIVATE&fbclid=PRIVATE' } })).url, '/?utm_source=x&utm_medium=social&utm_campaign=launch');
  for (const key of ['utm_source','utm_medium','utm_campaign']) {
    for (const value of ['PRIVATE','unknown-source','data:image/png;base64,PRIVATE','blob:PRIVATE','launch/PRIVATE','launch%00PRIVATE']) {
      assert.equal(payload(harness({ location: { search: '?' + key + '=' + value } })).url, '/');
    }
  }
});
test('duplicates are excluded, including differently encoded duplicate keys', () => {
  assert.equal(payload(harness({ location: { search: '?utm_source=x&utm_source=newsletter&utm_medium=email' } })).url, '/?utm_medium=email');
  assert.equal(payload(harness({ location: { search: '?utm_source=x&%75tm_source=x' } })).url, '/');
});
test('oversize queries are discarded without suppressing the fixed pageview', () => {
  assert.equal(payload(harness({ location: { search: '?q=' + 'PRIVATE'.repeat(400) + '&utm_source=x' } })).url, '/');
});
test('referrers are fixed approved origins, with no path, query or fragment', () => {
  for (const origin of ['https://www.google.com','https://www.bing.com','https://t.co','https://note.com']) {
    assert.equal(payload(harness({ referrer: origin + '/PRIVATE?q=PRIVATE#PRIVATE' })).referrer, origin + '/');
  }
});
test('unknown, malformed, non-HTTPS, credential-bearing and oversize referrers are empty', () => {
  for (const referrer of ['', 'not a URL', 'http://t.co/PRIVATE', 'https://www.note.com/PRIVATE', 'data:text/plain,PRIVATE','blob:https://www.google.com/PRIVATE','https://www.google.com.evil.test/PRIVATE','https://www.google.com:8443/PRIVATE','https://PRIVATE@www.google.com/','https://www.google.com/' + 'x'.repeat(2100)]) assert.equal(payload(harness({ referrer })).referrer, '', referrer);
});
test('language is an approved category and screen is numeric only', () => {
  assert.equal(payload(harness({ language: 'ja-JP' })).language, 'ja');assert.equal(payload(harness({ language: 'PRIVATE' })).language, 'other');
  for (const width of ['PRIVATE', 'data:image/PRIVATE', -1, Infinity, NaN, 32769, 1.5]) assert.equal(harness({ screen: { width } }).calls.length, 0);
});
test('duplicate script evaluation cannot double count the same document', () => {
  const h = harness();h.run();h.run();assert.equal(h.calls.length, 1);
});
test('network rejection, HTTP errors and synchronous failure never escape or retry', async () => {
  for (const options of [{ reject: true }, { status: 503 }, { throwFetch: true }]) {
    const h = harness(options);await new Promise(setImmediate);h.run();assert.equal(h.calls.length, 1);assert.deepEqual(h.forbiddenReads, []);
  }
});

test('approved note article and UTM become fixed origin and canonical values only', () => {
  const search = '?utm_source=note&utm_medium=social&utm_campaign=launch&q=PRIVATE&article=PRIVATE&utm_content=PRIVATE#PRIVATE';
  const h = harness({ referrer: 'https://note.com/PRIVATE_ARTICLE?title=PRIVATE#PRIVATE', location: { search } });
  const p = payload(h);assert.equal(p.referrer, 'https://note.com/');
  assert.equal(p.url, '/?utm_source=note&utm_medium=social&utm_campaign=launch');
  assert(!JSON.stringify(h.calls).includes('PRIVATE'));assert.deepEqual(h.forbiddenReads, []);
  assert.equal(payload(harness({ referrer: 'https://NOTE.COM:443/article' })).referrer, 'https://note.com/');
});
test('note does not approve subdomains, spoofed origins, credentials, protocols or arbitrary ports', () => {
  for (const referrer of ['https://www.note.com/article','https://sub.note.com/article','https://note.com.evil.test/article','https://evilnote.com/article','https://nоte.com/article','https://note.com@evil.test/article','https://PRIVATE:PRIVATE@note.com/article','http://note.com/article','blob:https://note.com/article','data:text/plain,note.com','javascript:note.com','file://note.com/article','wss://note.com/article','https://note.com:80/article','https://note.com:8443/article','https://note.com/'+'x'.repeat(2100)]) {
    assert.equal(payload(harness({ referrer })).referrer, '', referrer);
  }
});
test('note query edge cases preserve value whitelist and OFF/Preview gates', () => {
  const base = '&utm_medium=social&utm_campaign=launch';
  for (const search of ['?utm_source=note&utm_source=note'+base,'?utm_source=note&%75tm_source=PRIVATE'+base,'?utm_source=NOTE'+base,'?utm_source=note-PRIVATE'+base]) {
    assert.equal(payload(harness({ location: { search } })).url, '/?utm_medium=social&utm_campaign=launch');
  }
  assert.equal(payload(harness({ location: { search: '?utm_source=%6e%6f%74%65'+base } })).url, '/?utm_source=note&utm_medium=social&utm_campaign=launch');
  assert.equal(payload(harness({ location: { search: '?q='+'PRIVATE'.repeat(400)+'&utm_source=note'+base } })).url, '/');
  for (const key of ['utm_medium','utm_campaign']) assert.equal(payload(harness({ location: { search: '?'+key+'=note' } })).url, '/');
  assert.equal(harness({ disabled: true, referrer: 'https://note.com/article', location: { search: '?utm_source=note'+base } }).calls.length, 0);
  for (const origin of ['https://deploy-preview.my-listening-archive.pages.dev','https://1234abcd.my-listening-archive.pages.dev','https://kochitaro.github.io']) {
    assert.equal(harness({ referrer: 'https://note.com/article', location: { origin, search: '?utm_source=note'+base } }).calls.length, 0);
  }
});
