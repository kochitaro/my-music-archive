"""MON-01: isolated browser storage, mocked fetch, no live origin/collector access.

All HTTP(S) requests are fulfilled from explicit local files or aborted before
navigation. The adapter's fetch is replaced by a recording stub. No real records.
"""
import argparse
import json
import mimetypes
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://mylisteningarchive.com'
ENDPOINT = 'https://gateway.umami.is/api/send'
KEY = 'umami.disabled'
FIELDS = {'website', 'hostname', 'url', 'title', 'referrer', 'language', 'screen'}
MOCK = """(() => {
  window.fetch = (url, init) => {
    window.__recordMock({url: String(url), method: init.method,
      credentials: init.credentials, referrerPolicy: init.referrerPolicy,
      keepalive: init.keepalive, headers: init.headers, body: JSON.parse(init.body)});
    return Promise.resolve({ok: true, status: 200, json: async () => ({})});
  };
})();"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--engine', choices=['chromium', 'webkit'], default='chromium')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    rows, network_escapes, errors = [], [], []
    with sync_playwright() as pw:
        browser = getattr(pw, args.engine).launch(**(
            {'executable_path': '/usr/bin/chromium', 'args': ['--no-sandbox']}
            if args.engine == 'chromium' else {}))

        def context(full_app=False, exception=None, width=390):
            ctx = browser.new_context(service_workers='block', viewport={'width': width, 'height': 844})
            calls = []
            ctx.expose_binding('__recordMock', lambda _source, row: calls.append(row))
            ctx.add_init_script(MOCK)
            if exception:
                # No application code is executed on these adapter-only pages.
                ctx.add_init_script("""(() => {
                  if (location.pathname !== '/') return;
                """ + ("Object.defineProperty(window, 'localStorage', {get() {throw Error('synthetic getter failure');}});"
                       if exception == 'getter' else
                       "Storage.prototype.getItem = () => {throw Error('synthetic read failure');};") + '})();')

            def route(r):
                parsed = urlsplit(r.request.url)
                if parsed.scheme + '://' + parsed.netloc != ORIGIN:
                    network_escapes.append(r.request.url)
                    r.abort()
                    return
                path = parsed.path
                if path == '/' and not full_app:
                    r.fulfill(content_type='text/html', body='<script defer src="analytics.js"></script>')
                    return
                filename = 'index.html' if path == '/' else 'privacy.html' if path == '/privacy' else path.lstrip('/')
                file = (ROOT / filename).resolve()
                if file.parent == ROOT and file.is_file():
                    r.fulfill(body=file.read_bytes(), content_type=mimetypes.guess_type(file.name)[0] or 'application/octet-stream')
                else:
                    r.fulfill(status=404, body='not found')

            ctx.route('**/*', route)
            p = ctx.new_page()
            p.on('pageerror', lambda error: errors.append(str(error)))
            return ctx, p, calls

        def navigate(p, path):
            p.goto(ORIGIN + path, wait_until='load')

        def check_calls(calls, count):
            assert len(calls) == count, calls
            for call in calls:
                assert call['url'] == ENDPOINT
                assert set(call['body']) == {'type', 'payload'}
                assert call['body']['type'] == 'event'
                assert set(call['body']['payload']) == FIELDS
                assert call['body']['payload']['url'] == '/'
                assert call['method'] == 'POST' and call['credentials'] == 'omit'
                assert call['referrerPolicy'] == 'no-referrer' and call['keepalive'] is True
                assert call['headers'] == {'Content-Type': 'application/json'}
                assert KEY not in json.dumps(call)

        for flag in [None, '', 1, 'false', '0', ' ', '{invalid']:
            ctx, p, calls = context()
            navigate(p, '/privacy')
            assert not calls
            if flag is not None:
                p.evaluate('([key, value]) => localStorage.setItem(key, value)', [KEY, flag])
            navigate(p, '/')
            count = 1 if flag is None or flag == '' else 0
            check_calls(calls, count)
            p.reload(wait_until='load')
            check_calls(calls, count * 2)
            p.add_script_tag(content=(ROOT / 'analytics.js').read_text())
            check_calls(calls, count * 2)
            # Remove on the non-measuring page, then measure a fresh document.
            navigate(p, '/privacy')
            p.evaluate('key => localStorage.removeItem(key)', KEY)
            assert p.evaluate('key => localStorage.getItem(key)', KEY) is None
            check_calls(calls, count * 2)
            navigate(p, '/')
            check_calls(calls, count * 2 + 1)
            rows.append({'case': 'flag-' + repr(flag), 'status': 'pass',
                         'beforeRemovalMockCalls': count * 2, 'afterRemovalMockCalls': 1})
            ctx.close()

        for kind in ['getter', 'getItem']:
            ctx, p, calls = context(exception=kind)
            navigate(p, '/')
            p.reload(wait_until='load')
            check_calls(calls, 0)
            rows.append({'case': 'exception-' + kind, 'status': 'pass', 'mockCalls': 0})
            ctx.close()

        ctx, p, calls = context(full_app=True)
        navigate(p, '/privacy')
        for lang in ['ja', 'en']:
            assert p.locator('#' + lang + ' > section').count() == 14
            setting_text = p.locator('section[aria-labelledby="' + lang + '-5"]').inner_text()
            assert ('計測除外設定' if lang == 'ja' else 'measurement exclusion setting') in setting_text
            assert KEY not in p.locator('#' + lang).inner_text()
        assert 'Analytics start date: December 2, 2026' in p.locator('#en header').inner_text()
        assert '解析開始日：2026年12月2日' in p.locator('#ja header').inner_text()
        p.evaluate('key => localStorage.setItem(key, 1)', KEY)
        navigate(p, '/')
        p.evaluate('() => MLAReady')
        for section in ['listening', 'collection', 'live']:
            p.locator('[data-section="' + section + '"]').click()
        for language in ['ja', 'en']:
            p.locator('#ui-language').select_option(language)
        p.reload(wait_until='load')
        p.evaluate('() => MLAReady')
        check_calls(calls, 0)
        navigate(p, '/privacy')
        assert p.evaluate('key => localStorage.getItem(key)', KEY) == '1'
        p.evaluate('key => localStorage.removeItem(key)', KEY)
        assert p.evaluate('key => localStorage.getItem(key)', KEY) is None
        rows.append({'case': 'actual-app-navigation-and-bilingual-policy', 'status': 'pass', 'mockCalls': 0})
        ctx.close()
        for width in [390, 1280]:
            ctx, p, calls = context(width=width)
            for language in ['ja', 'en']:
                navigate(p, '/privacy#' + language)
                assert p.locator('#' + language).is_visible()
                assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
                assert p.locator('#' + language + ' > section').count() == 14
            check_calls(calls, 0)
            rows.append({'case': 'bilingual-policy-width-' + str(width), 'status': 'pass', 'mockCalls': 0})
            ctx.close()
        browser.close()

    assert not network_escapes, network_escapes
    assert not errors, errors
    result = {'engine': args.engine, 'passed': len(rows), 'cases': rows,
              'externalNetworkEscapes': network_escapes, 'pageErrors': errors,
              'collectorHTTPRequests': 0, 'mode': 'fetch stub plus local fulfill/abort routes'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
