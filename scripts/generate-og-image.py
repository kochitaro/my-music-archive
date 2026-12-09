"""Render official local assets; requires Python Pillow, Playwright and Chromium.
Run from any directory: python scripts/generate-og-image.py
No external requests or font substitutions are permitted.
"""
from pathlib import Path
import base64
import io
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BG = (17, 21, 27)
SCALE = 2


def asset(name, mime):
    return 'data:' + mime + ';base64,' + base64.b64encode((ROOT / name).read_bytes()).decode()


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1200, 'height': 630}, device_scale_factor=SCALE)
    page.route('**/*', lambda route: route.abort())
    page.set_content('''<style>
      @font-face {font-family:Official;src:url("''' + asset('josefin-sans.woff2', 'font/woff2') + '''");font-weight:100 700}
      body {margin:0;background:#11151b;color:#f0f1f3}
      img {display:block;height:236px;width:auto}
      div {font-family:Official;font-weight:400;font-size:64px;line-height:1.5;width:max-content}
      </style><img src="''' + asset('B-4.svg', 'image/svg+xml') + '''"><div>My Listening Archive</div>''')
    page.evaluate('document.fonts.ready')
    assert page.evaluate('document.fonts.check(\'400 64px Official\')')
    page.locator('img').evaluate('(img) => img.decode()')
    parts = []
    for selector in ['img', 'div']:
        shot = Image.open(io.BytesIO(page.locator(selector).screenshot())).convert('RGB')
        # Center the visible artwork, including the font's actual ink bounds.
        bounds = ImageChops.difference(shot, Image.new('RGB', shot.size, BG)).getbbox()
        assert bounds
        parts.append(shot.crop(bounds))
    browser.close()

canvas = Image.new('RGB', (1200 * SCALE, 630 * SCALE), BG)
gap = 48 * SCALE
y = (canvas.height - sum(p.height for p in parts) - gap) // 2
for part in parts:
    canvas.paste(part, ((canvas.width - part.width) // 2, y))
    y += part.height + gap
canvas.resize((1200, 630), Image.Resampling.LANCZOS).save(ROOT / 'og-image.png', optimize=True)
