#!/usr/bin/env python3
"""Render the Instagram image (1080x1350 JPEG) for one issue.

It opens issues/NNN.html in headless Chromium (requests to the site's host are
served from the local checkout, so the card shows the real domain) and calls
the site's own share renderer (assets/share.js → window.jur3aShare.render) with
the issue subtitle, in the 4:5 format. So the post looks exactly like the
"share as image" cards on the site.

Usage: python3 scripts/ig_image.py 032   → writes assets/ig/032.jpg
"""
import base64, io, json, mimetypes, pathlib, sys
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent


def issue(slug):
    for i in json.load(open(ROOT / "issues.json", encoding="utf-8"))["issues"]:
        if i["slug"] == slug:
            return i
    sys.exit(f"issue {slug} not found in issues.json")


def main():
    slug = sys.argv[1]
    meta = issue(slug)
    text = (meta.get("subtitle") or meta["title"]).strip()

    site = json.load(open(ROOT / "site.json", encoding="utf-8"))["site_url"].rstrip("/")
    host = urlparse(site).netloc

    def serve(route):
        u = urlparse(route.request.url)
        if u.netloc != host:            # analytics etc. — not needed for the image
            return route.abort()
        f = (ROOT / u.path.lstrip("/")).resolve()
        if ROOT not in f.parents or not f.is_file():
            return route.fulfill(status=404, body="")
        route.fulfill(status=200, body=f.read_bytes(),
                      content_type=mimetypes.guess_type(f.name)[0] or "application/octet-stream")

    url = f"{site}/issues/{slug}.html"

    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1200, "height": 900})
        page.route("**/*", serve)
        page.goto(url, wait_until="networkidle")
        page.wait_for_function("() => !!(window.jur3aShare && window.jur3aShare.render)")
        data_url = page.evaluate(
            """async (t) => {
                await document.fonts.ready;
                const cv = await window.jur3aShare.render(t, 'pt');
                return cv.toDataURL('image/png');
            }""",
            text,
        )
        b.close()

    from PIL import Image
    png = base64.b64decode(data_url.split(",", 1)[1])
    im = Image.open(io.BytesIO(png)).convert("RGB")
    if im.size != (1080, 1350):
        sys.exit(f"unexpected size {im.size}")
    out = ROOT / "assets" / "ig" / f"{slug}.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "JPEG", quality=90, optimize=True, progressive=True)
    print(out.relative_to(ROOT))


if __name__ == "__main__":
    main()
