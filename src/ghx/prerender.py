"""Pre-render the explorer's JS-filled text into site/index.html, so agents that don't run JS can read it.

The page's tiles, takeaways, notes, tables and adoption method are computed in the browser
(app.js, adoption.js, map.js). Rather than re-implement that logic in Python (two copies would
drift), we load the real page in headless Chrome with the default view state, dump the DOM, and
copy the filled elements back into the static HTML. The JS still overwrites them when it runs.
"""

from __future__ import annotations

import functools
import json
import os
import re
import shutil
import subprocess
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
]

# element id -> URL hash of the view that fills it
TARGETS = {
    "": ["a-tiles", "a-t-time", "a-t-map", "a-n-map", "a-t-onset", "a-t-size", "a-t-strip", "a-n-strip",
         "a-t-quad", "a-n-quad", "a-t-curves", "a-tbl", "a-method"],
    "view=growth": ["subtitle", "tiles", "n-tiles", "t-loc", "n-loc", "t-yoy", "t-turn", "g-t-map", "g-n-map", "t-ba", "n-ba",
                    "t-dec", "t-sc", "t-prs", "tbl", "gen"],
}


def find_chrome() -> str | None:
    for c in [os.environ.get("CHROME")] + CHROME_CANDIDATES:
        if c and (Path(c).exists() or shutil.which(c)):
            return c if Path(c).exists() else shutil.which(c)
    return None


class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def _dump(chrome: str, url: str) -> str:
    r = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
                        "--window-size=1400,4000", "--virtual-time-budget=30000", "--dump-dom", url],
                       capture_output=True, text=True, timeout=180)
    return r.stdout


def _span(doc: str, el_id: str) -> tuple[int, int] | None:
    """(start, end) of the inner HTML of the element with this id; tags of the same name are balanced."""
    m = re.search(r'<([a-zA-Z0-9]+)\b[^>]*\bid="%s"[^>]*>' % re.escape(el_id), doc)
    if not m:
        return None
    tag, depth = m.group(1), 1
    for t in re.finditer(r"<(/?)%s\b[^>]*>" % tag, doc[m.end():]):
        depth += -1 if t.group(1) else 1
        if depth == 0:
            return m.end(), m.end() + t.start()
    return None


def _clean(frag: str) -> str:
    """Keep the text and structure, drop the interactive bits (highlight stars, buttons, inline svg)."""
    # header tooltips carry definitions ("· = fewer than 6 months ago"): make them text, since agents don't hover
    frag = re.sub(r'<th\b([^>]*?)\stitle="([^"]+)"([^>]*)>(.*?)</th>',
                  lambda m: f'<th{m.group(1)}{m.group(3)}>{m.group(4)}<small class="muted"> ({m.group(2)})</small></th>',
                  frag, flags=re.S)
    frag = re.sub(r'\s(?:title|class)=""', "", frag)
    frag = re.sub(r"<button\b[^>]*>.*?</button>", "", frag, flags=re.S)
    frag = re.sub(r"<svg\b.*?</svg>", "", frag, flags=re.S)
    frag = re.sub(r'\s(?:style|tabindex|data-[\w-]+|aria-sort|role)="[^"]*"', "", frag)
    frag = re.sub(r"<!--.*?-->", "", frag, flags=re.S)
    return frag.strip()


def prerender(site_dir: Path, chrome: str | None = None) -> list[str]:
    """Fill site_dir/index.html's JS-rendered elements with their default-view content. Returns ids filled."""
    chrome = chrome or find_chrome()
    if not chrome:
        raise RuntimeError("no Chrome/Chromium found (set $CHROME)")
    index = site_dir / "index.html"
    generated = json.loads((site_dir / "data" / "data.json").read_text())["generated"][:10]
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(site_dir)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/index.html"
    try:
        frags: dict[str, str] = {}
        for h, ids in TARGETS.items():
            dom = _dump(chrome, base + ("#" + h if h else ""))
            if 'id="v-adoption"' not in dom:
                raise RuntimeError(f"headless Chrome returned no explorer page for #{h}")
            # the served page already holds last build's text: only trust a dump where the JS ran on this data
            if "<canvas" not in dom or f"Data generated {generated}" not in dom:
                raise RuntimeError(f"the page's JS did not render (#{h}): CDN or data.json unreachable?")
            for i in ids:
                sp = _span(dom, i)
                if sp and _clean(dom[sp[0]:sp[1]]):
                    frags[i] = _clean(dom[sp[0]:sp[1]])
    finally:
        srv.shutdown()

    src = index.read_text()
    for i, frag in frags.items():
        sp = _span(src, i)
        if sp:
            src = src[:sp[0]] + frag + src[sp[1]:]
    index.write_text(src)
    missing = [i for ids in TARGETS.values() for i in ids if i not in frags]
    if missing:
        print(f"prerender: nothing rendered for {', '.join(missing)}")
    return list(frags)
