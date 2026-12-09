'use strict';
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const { test } = require('node:test');
const source = fs.readFileSync(require('node:path').join(__dirname, '../analytics.js'), 'utf8');
function harness(options = {}) {
  const calls = [], forbiddenReads = [], storageReads = [];
  const storage = options.storage || new Map();
  if (Object.hasOwn(options, 'flag')) storage.set('umami.disabled', String(options.flag));
  let storageGets = 0;
  const denyStorage = key => { forbiddenReads.push('localStorage.' + String(key)); throw Error('Forbidden storage access'); };
  const flagStorage = new Proxy({}, {
    get(_, key) {
      if (key !== 'getItem') return denyStorage(key);
      return name => {
        storageReads.push(name);
        if (name !== 'umami.disabled') return denyStorage(name);
        if (options.throwGetItem) throw Error('Storage read unavailable');
        return storage.has(name) ? storage.get(name) : null;
      };
    },
    set(_, key) { return denyStorage(key); },
    ownKeys() { return denyStorage('enumeration'); },
  });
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
  Object.defineProperty(ctx, 'localStorage', { get() {
    storageGets++;
    if (options.throwStorage) throw Error('Storage access unavailable');
    return flagStorage;
  } });
  for (const key of ['indexedDB', 'sessionStorage', 'PerformanceObserver', 'XMLHttpRequest']) {
    Object.defineProperty(ctx, key, { get() { forbiddenReads.push(key); throw Error('Forbidden storage/performance API'); } });
  }
  const context = vm.createContext(ctx);
  const code = options.asIs ? source : options.disabled ? source.replace('const ENABLED = true;', 'const ENABLED = false;') : source.replace('const ENABLED = false;', 'const ENABLED = true;');
  function run() { vm.runInContext(code, context); }
  run();return { calls, forbiddenReads, storageReads, storage, run, get storageGets() { return storageGets; } };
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
test('strict payload and HTTP options; only the opt-out storage key may be read', () => {
  const h = harness({ location: { search: '?q=PRIVATE_RECORD&recordId=PRIVATE_ID#private' } });
  const p = payload(h), c = h.calls[0];
  assert.deepEqual(Object.keys(p).sort(), ['hostname','language','referrer','screen','title','url','website']);
  assert.equal(p.url, '/');assert.equal(p.title, 'My Listening Archive');assert.equal(p.screen, '1280x720');
  assert.equal(c.url, 'https://gateway.umami.is/api/send');assert.equal(c.method, 'POST');
  assert.equal(c.credentials, 'omit');assert.equal(c.referrerPolicy, 'no-referrer');assert.equal(c.keepalive, true);
  assert.deepEqual(Object.keys(c.headers), ['Content-Type']);assert.equal(c.body.type, 'event');
  assert.deepEqual(h.forbiddenReads, []);assert(!JSON.stringify(c).includes('PRIVATE'));
  assert.deepEqual(h.storageReads, ['umami.disabled']);
});

test('unset and empty opt-out values preserve the full existing request', () => {
  const unset = harness(), empty = harness({ flag: '' });
  assert.equal(JSON.stringify(empty.calls), JSON.stringify(unset.calls));
  for (const h of [unset, empty]) {
    assert.equal(h.calls.length, 1);
    assert.deepEqual(h.storageReads, ['umami.disabled']);
    assert.deepEqual(h.forbiddenReads, []);
  }
});

test('official numeric 1 and every nonempty stored string suppress all sends', () => {
  for (const flag of [1, '1', 'true', 'false', '0', 'null', ' ', '\n', '{invalid', 'MON01_SYNTHETIC_FLAG'.repeat(500)]) {
    const h = harness({ flag });
    assert.deepEqual(h.calls, []);
    assert.deepEqual(h.storageReads, ['umami.disabled']);
    assert.deepEqual(h.forbiddenReads, []);
  }
});

test('localStorage getter and getItem exceptions skip analytics without escaping', () => {
  for (const options of [{ throwStorage: true }, { throwGetItem: true }]) {
    const h = harness(options);
    assert.deepEqual(h.calls, []);
    assert.equal(h.storageGets, 1);
    assert.deepEqual(h.forbiddenReads, []);
  }
});

test('operator removal restores the unchanged request in a fresh document', () => {
  const storage = new Map([['umami.disabled', '1'], ['synthetic-private-record', 'MON01_PRIVATE_CANARY']]);
  const excluded = harness({ storage });assert.deepEqual(excluded.calls, []);
  storage.delete('umami.disabled'); // Operator action, not adapter behavior.
  const resumed = harness({ storage });
  assert.equal(JSON.stringify(resumed.calls), JSON.stringify(harness().calls));
  assert.equal(storage.get('synthetic-private-record'), 'MON01_PRIVATE_CANARY');
  assert.deepEqual(resumed.storageReads, ['umami.disabled']);
  assert(!JSON.stringify(resumed.calls).includes('MON01_PRIVATE_CANARY'));
});

test('reloads remain excluded and flag disappearance resumes normal measurement', () => {
  const storage = new Map([['umami.disabled', '1']]);
  for (let reload = 0; reload < 3; reload++) assert.deepEqual(harness({ storage }).calls, []);
  storage.delete('umami.disabled');
  for (let reload = 0; reload < 2; reload++) assert.equal(harness({ storage }).calls.length, 1);
});

test('OFF, noncanonical origins and non-root paths do not access storage', () => {
  for (const options of [{ disabled: true }, { location: { origin: 'https://www.mylisteningarchive.com' } }, { location: { pathname: '/privacy' } }]) {
    const h = harness({ ...options, throwStorage: true });
    assert.deepEqual(h.calls, []);assert.equal(h.storageGets, 0);
  }
});

test('sent documents do not reread storage or send again after flag changes', () => {
  const h = harness();
  h.storage.set('umami.disabled', '1');h.run();
  h.storage.delete('umami.disabled');h.run();
  assert.equal(h.calls.length, 1);assert.equal(h.storageGets, 1);
});

test('exclusion never writes, enumerates or reads other storage keys', () => {
  const storage = new Map([['umami.disabled', '1'], ['synthetic-private-record', 'MON01_PRIVATE_CANARY']]);
  const before = [...storage];
  const h = harness({ storage });h.run();
  assert.deepEqual([...storage], before);
  assert.deepEqual(h.calls, []);assert.deepEqual(h.forbiddenReads, []);
  assert.deepEqual(h.storageReads, ['umami.disabled', 'umami.disabled']);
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
