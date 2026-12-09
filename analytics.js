// MLA's local collection adapter. No external tracker code or archive-data access.
(() => {
  'use strict';
  // Release gate: change only after operator-approved Cloudflare RUM removal/cutover.
  const ENABLED = true;
  const ORIGIN = 'https://mylisteningarchive.com';
  const ENDPOINT = 'https://gateway.umami.is/api/send';
  const WEBSITE = '854f0900-2a66-42b4-bd2e-6aa663b014f6';
  const UTM = {
    utm_source: ['newsletter', 'x', 'note'],
    utm_medium: ['email', 'social'],
    utm_campaign: ['launch'],
  };
  const REFERRERS = ['https://www.google.com', 'https://www.bing.com', 'https://t.co', 'https://note.com'];

  try {
    if (!ENABLED || location.origin !== ORIGIN || location.pathname !== '/') return;
    const once = Symbol.for('mla.analytics.pageview.sent');
    if (globalThis[once]) return;
    // Read only the opt-out flag; storage errors skip this pageview via the outer catch.
    if (localStorage.getItem('umami.disabled')) return;

    const safeQuery = new URLSearchParams();
    // Excessive/unknown input never becomes analytics data; the fixed pageview remains.
    if (location.search.length <= 2048) {
      const query = new URLSearchParams(location.search);
      for (const [key, allowed] of Object.entries(UTM)) {
        const values = query.getAll(key);
        if (values.length === 1 && allowed.includes(values[0])) safeQuery.set(key, values[0]);
      }
    }

    let referrer = '';
    if (document.referrer.length <= 2048) {
      try {
        const parsed = new URL(document.referrer);
        // Return a predefined value, never an input URL/path/query/fragment/credential/port.
        if (parsed.protocol === 'https:' && !parsed.username && !parsed.password) {
          const allowed = REFERRERS.find(origin => parsed.origin === origin);
          if (allowed) referrer = allowed + '/';
        }
      } catch {}
    }
    const width = screen.width, height = screen.height;
    if (![width, height].every(n => Number.isInteger(n) && n >= 0 && n <= 32768)) return;
    const language = navigator.language.split('-')[0];
    const payload = {
      website: WEBSITE,
      hostname: 'mylisteningarchive.com',
      url: '/' + (safeQuery.size ? '?' + safeQuery.toString() : ''),
      title: 'My Listening Archive',
      referrer,
      language: ['ja', 'en'].includes(language) ? language : 'other',
      screen: width + 'x' + height,
    };
    globalThis[once] = true;
    // No retry/queue, no response identifiers retained. Errors cannot block MLA.
    void fetch(ENDPOINT, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ type: 'event', payload }),
      credentials: 'omit',
      referrerPolicy: 'no-referrer',
      keepalive: true,
      signal: AbortSignal.timeout(2500),
    }).catch(() => {});
  } catch {}
})();
