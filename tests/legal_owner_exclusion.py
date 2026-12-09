"""Focused owner-dialog and adapter integration checks; every request is local/mock.

Chromium models standalone detection and separate stores. These checks are NOT
Safari/iPhone Home Screen execution evidence. Real-device verification is separate.
No application archive, photos, backup data, live origin, or collector is accessed.
"""
import argparse
import json
import mimetypes
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://mylisteningarchive.com'
KEY = 'umami.disabled'
ENDPOINT = 'https://gateway.umami.is/api/send'
FIELDS = {'website', 'hostname', 'url', 'title', 'referrer', 'language', 'screen'}

INIT = r"""(() => {
 if (!['http:', 'https:'].includes(location.protocol)) return;
 const mode = MODE;
 Object.defineProperty(navigator, 'standalone', {value: mode === 'apple'});
 const originalMedia = window.matchMedia.bind(window);
 window.matchMedia = query => query === '(display-mode: standalone)'
   ? {matches: mode === 'media', media: query} : originalMedia(query);
 const storage = window.localStorage;
 const get = Storage.prototype.getItem, set = Storage.prototype.setItem;
 const remove = Storage.prototype.removeItem;
 set.call(storage, 'unrelated-test-sentinel', 'unchanged');
 window.__fault = null; window.__mutated = false;
 window.__testFlag = {
  get: () => get.call(storage, 'umami.disabled'),
  set: value => value === null ? remove.call(storage, 'umami.disabled') : set.call(storage, 'umami.disabled', value),
  sentinel: () => get.call(storage, 'unrelated-test-sentinel')
 };
 function log(method, key) { window.__audit({method, key: key == null ? null : String(key)}); }
 Object.defineProperty(window, 'localStorage', {get() {
  if (window.__fault === 'getter') { log('localStorage-getter-error', 'umami.disabled'); throw Error('synthetic'); }
  return storage;
 }});
 Storage.prototype.getItem = function(key) {
  log('getItem', key);
  if (window.__fault === 'read' || (window.__fault === 'readback' && window.__mutated)) throw Error('synthetic');
  return get.call(this, key);
 };
 Storage.prototype.setItem = function(key, value) {
  log('setItem', key);
  if (window.__fault === 'write') throw Error('synthetic');
  window.__mutated = true;
  if (window.__fault !== 'set-noop') return set.call(this, key, value);
 };
 Storage.prototype.removeItem = function(key) {
  log('removeItem', key);
  if (window.__fault === 'remove') throw Error('synthetic');
  window.__mutated = true;
  if (window.__fault !== 'remove-noop') return remove.call(this, key);
 };
 Storage.prototype.clear = function() { log('clear', null); throw Error('Forbidden storage clear'); };
 Storage.prototype.key = function() { log('key', null); throw Error('Forbidden storage enumeration'); };
 for (const name of ['indexedDB', 'sessionStorage']) Object.defineProperty(window, name, {get() {
  log(name, null); throw Error('Forbidden storage access');
 }});
 Object.defineProperty(document, 'cookie', {get() {log('cookie-read', null); throw Error('Forbidden cookie');}, set() {log('cookie-write', null); throw Error('Forbidden cookie');}});
 window.fetch = (url, init = {}) => {
  window.__fetchMock({url: String(url), method: init.method, credentials: init.credentials,
   referrerPolicy: init.referrerPolicy, keepalive: init.keepalive,
   headers: init.headers, body: init.body ? JSON.parse(init.body) : null});
  return Promise.resolve({ok: true});
 };
 navigator.sendBeacon = () => {log('sendBeacon', null); return false;};
 window.XMLHttpRequest = class { constructor() {log('XMLHttpRequest', null); throw Error('Forbidden network');} };
})();"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    results, contexts, external, errors = [], [], [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])

        def setup(ctx, mode='apple', base=ORIGIN):
            calls, audit = [], []
            ctx.expose_binding('__fetchMock', lambda _source, row: calls.append(row))
            ctx.expose_binding('__audit', lambda _source, row: audit.append(row))
            ctx.add_init_script(INIT.replace('MODE', json.dumps(mode)))

            def route(r):
                url = urlsplit(r.request.url)
                if url.scheme + '://' + url.netloc != base:
                    external.append(r.request.url)
                    r.abort()
                    return
                path = url.path
                if path == '/':
                    # Adapter-only fixture intentionally avoids application/archive code.
                    r.fulfill(content_type='text/html', body='<html><body><script defer src="/analytics.js"></script></body></html>')
                    return
                name = path.rsplit('/', 1)[-1]
                if name in ('privacy', 'privacy.html') or path in ('/wrong', '/privacy/'):
                    name = 'privacy.html'
                elif name in ('terms', 'terms.html'):
                    name = 'terms.html'
                if name in ('privacy.html', 'terms.html', 'legal.js', 'legal.css', 'analytics.js'):
                    r.fulfill(content_type=mimetypes.guess_type(name)[0] or 'text/plain', body=(ROOT / name).read_bytes())
                else:
                    r.fulfill(status=404, body='mock not found')

            ctx.route('**/*', route)
            ctx.on('page', lambda p: p.on('pageerror', lambda e: errors.append(str(e))))
            p = ctx.new_page()
            item = {'ctx': ctx, 'p': p, 'mode': mode, 'base': base, 'calls': calls, 'audit': audit}
            contexts.append(item)
            return item

        def fresh(mode='apple', base=ORIGIN, width=390):
            return setup(browser.new_context(service_workers='block', has_touch=True,
                         viewport={'width': width, 'height': 844}), mode, base)

        def nav(x, path='/privacy#ja'):
            x['p'].goto(x['base'] + path, wait_until='load')

        def tap(x, count=5, lang=None):
            p = x['p']
            lang = lang or p.evaluate('document.documentElement.lang')
            title = p.locator('#title-' + lang)
            for _ in range(count):
                title.tap()

        def opened(x):
            return x['p'].locator('dialog#mla-owner-exclusion')

        def button(x, action):
            return opened(x).locator('[data-owner-action="' + action + '"]')

        def flag(x):
            return x['p'].evaluate('__testFlag.get()')

        def seed(x, value):
            x['p'].evaluate('v => __testFlag.set(v)', value)

        def pass_case(name, **more):
            results.append({'case': name, 'status': 'passed', **more})

        # Runtime gates: a regular context is explicitly a NEGATIVE control, not a PWA.
        for mode, base, path in [
            ('browser', ORIGIN, '/privacy#ja'),
            ('apple', 'https://kochitaro.github.io', '/my-music-archive/privacy.html#ja'),
            ('apple', 'http://mylisteningarchive.com', '/privacy#ja'),
            ('apple', 'https://www.mylisteningarchive.com', '/privacy#ja'),
            ('apple', 'https://mylisteningarchive.com:8443', '/privacy#ja'),
            ('apple', ORIGIN, '/terms#ja'), ('apple', ORIGIN, '/wrong#ja'),
            ('apple', ORIGIN, '/privacy/#ja'),
        ]:
            x = fresh(mode, base); nav(x, path); tap(x, 6)
            expect(opened(x)).to_have_count(0)
            assert x['audit'] == [] and x['calls'] == []
            pass_case('gate-' + mode + '-' + base + path)

        for mode, path in [('apple', '/privacy#ja'), ('media', '/privacy.html#en')]:
            x = fresh(mode); nav(x, path); p = x['p']
            original_text = p.locator('main').inner_text()
            original_box = p.locator('h1:visible').bounding_box()
            tap(x, 4); expect(opened(x)).to_have_count(0)
            assert x['audit'] == []
            tap(x, 1); expect(opened(x)).to_be_visible()
            assert opened(x).get_attribute('lang') == ('ja' if mode == 'apple' else 'en')
            assert p.evaluate('document.activeElement.dataset.ownerAction') == 'cancel'
            expect(button(x, 'cancel')).to_have_text('キャンセル' if mode == 'apple' else 'Cancel')
            assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
            button(x, 'cancel').click(); expect(opened(x)).to_have_count(0)
            assert flag(x) is None and p.locator('main').inner_text() == original_text
            assert p.locator('h1:visible').bounding_box()['width'] == original_box['width']
            assert not any(a['method'] in ('setItem', 'removeItem') for a in x['audit'])
            pass_case('five-taps-and-cancel-' + mode)

        # A second title/non-title click and idle gap reset a sequence.
        x = fresh(); nav(x); p = x['p']; tap(x, 3)
        p.locator('#ja header p').tap(); tap(x, 2); expect(opened(x)).to_have_count(0)
        p.locator('#ja header p').tap(); tap(x, 3)
        p.wait_for_timeout(1100); tap(x, 2); expect(opened(x)).to_have_count(0)
        p.locator('[data-language="en"]').tap(); tap(x, 4); expect(opened(x)).to_have_count(0)
        tap(x, 1); expect(opened(x)).to_be_visible(); button(x, 'cancel').click()
        pass_case('sequence-reset-other-target-idle-language')

        # Status truthiness is the existing adapter's rule; cancel never normalizes a value.
        for value, excluded in [(None, False), ('', False), ('0', True)]:
            x = fresh(); nav(x); seed(x, value); tap(x)
            expect(x['p'].locator('#mla-owner-exclusion-state')).to_have_text(
                '現在：除外中' if excluded else '現在：除外なし（通常の計測条件が適用されます）')
            button(x, 'cancel').click(); assert flag(x) == value
            pass_case('status-and-cancel-' + repr(value))

        # Actual UI -> unchanged adapter: positive control, exclude, reload, remove, measure.
        x = fresh(); nav(x); nav(x, '/')
        assert len(x['calls']) == 1
        nav(x); tap(x); button(x, 'set').click()
        expect(x['p'].locator('#mla-owner-exclusion-result')).to_have_text('除外設定を保存し、読み戻しを確認しました。')
        expect(button(x, 'cancel')).to_have_text('閉じる')
        assert flag(x) == '1'; button(x, 'cancel').click()
        baseline = len(x['calls']); nav(x, '/'); x['p'].reload(wait_until='load')
        assert len(x['calls']) == baseline
        nav(x, '/privacy#en'); tap(x); expect(x['p'].locator('#mla-owner-exclusion-state')).to_have_text('Current status: Excluded')
        button(x, 'unset').click(); assert flag(x) is None
        expect(x['p'].locator('#mla-owner-exclusion-result')).to_contain_text('Removal was verified.')
        button(x, 'cancel').click(); nav(x, '/'); assert len(x['calls']) == baseline + 1
        for call in x['calls']:
            assert call['url'] == ENDPOINT and call['method'] == 'POST'
            assert set(call['body']) == {'type', 'payload'} and call['body']['type'] == 'event'
            assert set(call['body']['payload']) == FIELDS and KEY not in json.dumps(call)
            assert call['credentials'] == 'omit' and call['referrerPolicy'] == 'no-referrer' and call['keepalive'] is True
        pass_case('dialog-set-reload-unset-adapter-integration', beforeSetMockRequests=1, excludedReloadMockRequests=0, afterRemovalMockRequests=1, payloadFieldsUnchanged=7)

        # Error and verification-mismatch cases must never claim success.
        for fault, action, initial in [
            ('getter', None, None), ('read', None, None),
            ('write', 'set', None), ('readback', 'set', None), ('set-noop', 'set', None),
            ('remove', 'unset', '1'), ('remove-noop', 'unset', '1'),
        ]:
            x = fresh(); nav(x); seed(x, initial)
            x['p'].evaluate('f => {__fault = f; __mutated = false}', fault)
            tap(x)
            if action is None:
                expect(button(x, 'set')).to_be_disabled(); expect(button(x, 'unset')).to_be_disabled()
                expect(x['p'].locator('#mla-owner-exclusion-state')).to_have_text('現在：設定を確認できません')
            else:
                button(x, action).click()
                expect(x['p'].locator('#mla-owner-exclusion-result')).to_contain_text('変更の成功を確認できませんでした。')
            assert not x['calls']; button(x, 'cancel').click()
            pass_case('storage-error-or-mismatch-' + fault)

        # A formerly valid dialog must not write after the URL no longer qualifies.
        x = fresh(); nav(x); tap(x); x['p'].evaluate("history.pushState(null, '', '/terms')")
        button(x, 'set').click(); expect(opened(x)).to_have_count(0)
        assert flag(x) is None and not any(a['method'] == 'setItem' for a in x['audit'])
        pass_case('action-rechecks-context')

        # Keyboard cancel, repeated opening, and no stacking on later title taps.
        x = fresh(); nav(x); tap(x); x['p'].keyboard.press('Escape'); expect(opened(x)).to_have_count(0)
        tap(x); expect(opened(x)).to_have_count(1); button(x, 'cancel').click()
        pass_case('native-escape-cleanup-and-reopen')

        x = fresh('media'); nav(x, '/privacy#en'); tap(x)
        button(x, 'set').click()
        expect(x['p'].locator('#mla-owner-exclusion-result')).to_have_text('The exclusion setting was saved and read back successfully.')
        expect(button(x, 'cancel')).to_have_text('Close')
        assert flag(x) == '1'; button(x, 'cancel').click(); nav(x, '/')
        assert x['calls'] == []
        pass_case('english-set-success-and-adapter-exclusion')

        x = fresh(); nav(x); alerts = []
        x['p'].on('dialog', lambda d: (alerts.append(d.message), d.dismiss()))
        x['p'].evaluate('HTMLDialogElement.prototype.showModal = undefined')
        tap(x); expect(opened(x)).to_have_count(0)
        assert alerts == ['この環境では設定ダイアログを表示できません。']
        assert x['audit'] == [] and flag(x) is None
        pass_case('unsupported-native-dialog-no-storage-access')

        # Independent real browser stores and a browser PROCESS restart retain the flag.
        # navigator/media are explicit stubs: this is not an iPhone storage implementation test.
        normal = fresh('browser'); nav(normal); seed(normal, '1')
        with tempfile.TemporaryDirectory(prefix='mla-owner-synthetic-profile-') as profile:
            appctx = pw.chromium.launch_persistent_context(profile, executable_path='/usr/bin/chromium',
                        args=['--no-sandbox'], service_workers='block', viewport={'width': 390, 'height': 844}, has_touch=True)
            app = setup(appctx); nav(app); assert flag(app) is None
            nav(app, '/'); assert len(app['calls']) == 1
            nav(app); tap(app); button(app, 'set').click(); assert flag(app) == '1'
            assert flag(normal) == '1'; appctx.close()
            appctx = pw.chromium.launch_persistent_context(profile, executable_path='/usr/bin/chromium',
                        args=['--no-sandbox'], service_workers='block', viewport={'width': 390, 'height': 844}, has_touch=True)
            restarted = setup(appctx); nav(restarted); tap(restarted)
            expect(restarted['p'].locator('#mla-owner-exclusion-state')).to_have_text('現在：除外中')
            button(restarted, 'cancel').click(); nav(restarted, '/'); restarted['p'].reload(wait_until='load')
            assert restarted['calls'] == []
            nav(restarted); tap(restarted); button(restarted, 'unset').click(); button(restarted, 'cancel').click()
            assert flag(normal) == '1'; nav(restarted, '/'); assert len(restarted['calls']) == 1
            appctx.close()
        pass_case('separate-stores-and-process-restart', normalSettingDoesNotExcludeApp=True, afterAppSettingRestartMockRequests=0, removalDoesNotChangeNormalStore=True)

        for x in contexts:
            assert all(a['key'] == KEY and a['method'] in ('getItem', 'setItem', 'removeItem', 'localStorage-getter-error') for a in x['audit']), x['audit']
            for call in x['calls']:
                assert call['url'] == ENDPOINT and set(call['body']['payload']) == FIELDS
                assert KEY not in json.dumps(call)
            if x['p'].is_closed():
                continue
            assert x['p'].evaluate('__testFlag.sentinel()') == 'unchanged'
            x['ctx'].close()
        assert not external, external
        assert not errors, errors
        browser.close()

    result = {'status': 'passed', 'casesPassed': len(results), 'cases': results,
              'engine': 'Chromium with explicit standalone-property/media stubs and independent synthetic profiles',
              'actualIPhoneOrSafariStandaloneValidated': False, 'collectorHTTPRequests': 0,
              'externalRequestsEscapedRouting': external, 'pageErrors': errors,
              'otherStorageAccesses': 0, 'functionalSuitesRerun': False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
