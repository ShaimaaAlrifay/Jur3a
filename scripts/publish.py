#!/usr/bin/env python3
"""Publish due posts in posts/*.yml to Instagram (@jur.3a) through the Graph API.

Env:
  INSTAGRAM_ACCESS_TOKEN, INSTAGRAM_USER_ID   (required unless DRY_RUN)
  IMAGE_BASE_URL  public URL of the repo root (e.g. https://jur3a.shhhhh.me/); default: raw.githubusercontent.com
  DRY_RUN=1       print what would be published, publish nothing
  POST_FILE       publish this one file now, whatever its publish_at
"""
import datetime, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "posts"
DONE = POSTS / "published"
API = "https://graph.facebook.com/v25.0"
RIYADH = datetime.timezone(datetime.timedelta(hours=3))
POLL_EVERY, POLL_TRIES = 5, 60  # up to 5 minutes per container


class Fail(Exception):
    pass


def graph(method, path, **params):
    """One Graph API call; raises Fail with Meta's own error message."""
    url, data = f"{API}/{path}", urllib.parse.urlencode(params).encode()
    if method == "GET":
        url, data = f"{url}?{data.decode()}", None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Authorization": f"Bearer {os.environ['INSTAGRAM_ACCESS_TOKEN']}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try:
            err = json.loads(body)["error"]
            msg = err.get("error_user_msg") or err.get("message")
        except Exception:
            msg = body[:300]
        raise Fail(f"Graph API رجّع خطأ ({e.code}) في {method} {path}: {msg}")


def when(post):
    try:
        return datetime.datetime.strptime(str(post.get("publish_at", ""))[:16], "%Y-%m-%d %H:%M").replace(tzinfo=RIYADH)
    except ValueError:
        raise Fail('publish_at لازم يكون بالصيغة "2026-12-03 09:00" (توقيت الرياض)')


def check(post):
    """Validate before any API call; returns the public image URLs."""
    when(post)
    cap, imgs = post.get("caption"), post.get("images")
    if not isinstance(cap, str) or not cap.strip():
        raise Fail("الكابشن فاضي")
    if len(cap) > 2200:
        raise Fail(f"الكابشن طويل: {len(cap)} حرف والحد 2200")
    if not isinstance(imgs, list) or not 1 <= len(imgs) <= 10:
        raise Fail("images لازم تكون قائمة فيها من صورة لين 10 صور")
    base = os.environ.get("IMAGE_BASE_URL") or \
        f"https://raw.githubusercontent.com/{os.environ.get('GITHUB_REPOSITORY', 'ShaimaaAlrifay/Jur3a')}/main/"
    urls = []
    for img in imgs:
        img = str(img)
        if img.startswith("https://"):
            urls.append(img)
            continue
        f = ROOT / img
        if not f.is_file():
            raise Fail(f"الصورة مو موجودة: {img}")
        if f.read_bytes()[:3] != b"\xff\xd8\xff":
            raise Fail(f"الصورة مو JPEG: {img}")
        urls.append(base.rstrip("/") + "/" + urllib.parse.quote(img.lstrip("/")))
    return urls


def wait(cid):
    for _ in range(POLL_TRIES):
        s = graph("GET", cid, fields="status_code,status").get("status_code")
        if s == "FINISHED":
            return
        if s in ("ERROR", "EXPIRED"):
            raise Fail(f"انستقرام رفض تجهيز الميديا ({s}). تأكدوا إن رابط الصورة عام وإنها JPEG ونسبتها بين 4:5 و 1.91:1")
        time.sleep(POLL_EVERY)
    raise Fail("انتهى وقت الانتظار وانستقرام ما خلّص تجهيز الميديا")


def publish(urls, caption):
    user = os.environ["INSTAGRAM_USER_ID"]
    if len(urls) == 1:
        cid = graph("POST", f"{user}/media", image_url=urls[0], caption=caption)["id"]
    else:
        kids = []
        for u in urls:
            kids.append(graph("POST", f"{user}/media", image_url=u, is_carousel_item="true")["id"])
            wait(kids[-1])
        cid = graph("POST", f"{user}/media", media_type="CAROUSEL", children=",".join(kids), caption=caption)["id"]
    wait(cid)
    mid = graph("POST", f"{user}/media_publish", creation_id=cid)["id"]
    return mid, graph("GET", mid, fields="permalink").get("permalink", "")


def archive(path, mid, link):
    # Append instead of re-dumping, so the caption and comments keep their original formatting.
    now = datetime.datetime.now(RIYADH).strftime("%Y-%m-%d %H:%M")
    text = path.read_text(encoding="utf-8").rstrip("\n")
    text += f'\npublished:\n  at: "{now}"\n  media_id: "{mid}"\n  permalink: "{link}"\n'
    DONE.mkdir(exist_ok=True)
    (DONE / path.name).write_text(text, encoding="utf-8")
    path.unlink()


def main():
    dry = os.environ.get("DRY_RUN") in ("1", "true")
    one = os.environ.get("POST_FILE", "").strip()
    if one:
        f = Path(one) if Path(one).is_file() else POSTS / Path(one).name
        if not f.is_file():
            print(f"❌ الملف مو موجود: {one}")
            return 1
        files = [f]
    else:
        files = [f for f in sorted(POSTS.glob("*.y*ml")) if not f.name.startswith("_")]
    if not dry and not (os.environ.get("INSTAGRAM_ACCESS_TOKEN") and os.environ.get("INSTAGRAM_USER_ID")):
        print("❌ INSTAGRAM_ACCESS_TOKEN أو INSTAGRAM_USER_ID ناقص في GitHub Secrets")
        return 1

    now, due, failed = datetime.datetime.now(RIYADH), [], 0
    for f in files:
        try:
            post = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
            if one or when(post) <= now:
                due.append((when(post), f, post))
            else:
                print(f"⏳ {f.name}: موعده {when(post):%Y-%m-%d %H:%M}")
        except (Fail, yaml.YAMLError) as e:
            failed += 1
            print(f"❌ {f.name}: {e}")

    for _, f, post in sorted(due, key=lambda x: x[0]):
        try:
            urls = check(post)
            if dry:
                print(f"🧪 {f.name}: بينشر {len(urls)} صورة\n   " + "\n   ".join(urls) + f"\n   الكابشن: {post['caption'][:80]!r}")
                continue
            mid, link = publish(urls, post["caption"])
            archive(f, mid, link)
            print(f"✅ {f.name}: انتشر {link}")
        except Fail as e:
            failed += 1
            print(f"❌ {f.name}: {e}")

    if not due:
        print("ما فيه بوستات جا وقتها.")
    if failed:
        print(f"\n{failed} بوست فشل. شوفوا الأخطاء فوق.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
