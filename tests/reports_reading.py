"""Compatibility entry point. Current reading/PNG specification lives in reports_browser.py."""
from pathlib import Path
import runpy
if __name__=='__main__':runpy.run_path(str(Path(__file__).with_name('reports_browser.py')),run_name='__main__')
