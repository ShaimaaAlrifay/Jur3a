#!/usr/bin/env python3
"""Post one جرعة issue to Instagram (@jur.3a) with the official Graph API.

Uses the Instagram API with Facebook Login (graph.facebook.com) and a System User
token that never expires. Secrets: IG_USER_ID, IG_ACCESS_TOKEN.

  python3 scripts/ig_post.py check                 → token + account check, no posting
  python3 scripts/ig_post.py caption 032           → print the caption that would be posted
  python3 scripts/ig_post.py post 032 IMAGE_URL    → post (skips if this issue is already on the account)

Every caption ends with «جرعة #N». Before posting, the script looks at the account's
recent posts and skips if one already carries that marker, so an issue is never
posted twice even if a run is repeated.
"""
import json, os, pathlib, re, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://graph.facebook.com/v23.0"

TAGS = {
    "خلاصة التقنية": "#تقنية #ذكاء_اصطناعي #أخبار_التقنية #تكنولوجيا",
    "التسويق": "#تسويق #تسويق_رقمي #براند #ريادة_أعمال",
    "قصص وأدب عربي": "#أدب_عربي #قصص #تراث_عربي #ثقافة",
    "الصحة البدنية": "#صحة #لياقة #نمط_حياة_صحي #رياضة",
    "الصحة النفسية": "#صحة_نفسية #وعي #تطوير_الذات #هدوء",
    "المهارات الناعمة": "#تطوير_الذات #مهارات #مهارات_ناعمة #تواصل",
    "إدارة المنتجات": "#إدارة_المنتجات #منتجات_رقمية #تقنية #ريادة_أعمال",
    "تراث سعودي": "#تراث_سعودي #السعودية #تاريخ #ثقافة",
    "تطوير التطبيقات": "#برمجة #تطوير_التطبيقات #مطورين #تقنية",
    "ريادة الأعمال": "#ريادة_أعمال #ستارت_أب #مشاريع #أعمال",
    "هندسة البرمجيات": "#برمجة #هندسة_البرمجيات #مطورين #تقنية",
}
DEFAULT_TAGS = "#معرفة #تطوير_الذات #نشرة_بريدية #ثقافة"


class ApiError(Exception):
    def __init__(self, status, err):
        self.status, self.err = status, err or {}
        super().__init__(f"HTTP {status}: {self.err.get('message', err)} (code {self.err.get('code')})")


def call(method, path, **params):
    token = os.environ["IG_ACCESS_TOKEN"].strip()
    params["access_token"] = token
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET":
        req = urllib.request.Request(f"{url}?{data.decode()}")
    else:
        req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            err = json.load(e).get("error", {})
        except Exception:
            err = {"message": "unreadable error body"}
        raise ApiError(e.code, err) from None


def explain(e):
    code = e.err.get("code")
    if code == 190:
        return "التوكن انتهى أو انلغى — ولّدوا توكن جديد للـ System User وحدّثوا IG_ACCESS_TOKEN في GitHub."
    if code in (10, 200) or (isinstance(code, int) and 200 <= code < 300):
        return "صلاحية ناقصة — تأكدوا إن التوكن فيه instagram_content_publish و instagram_basic."
    if code == 9004 or "media" in str(e.err.get("message", "")).lower():
        return "إنستقرام ما قدر يحمّل الصورة من الرابط."
    return ""


def issue(slug):
    for i in json.load(open(ROOT / "issues.json", encoding="utf-8"))["issues"]:
        if i["slug"] == slug:
            return i
    sys.exit(f"issue {slug} not found")


def marker(i):
    return f"جرعة #{i['number']}"


def caption(slug):
    i = issue(slug)
    f = ROOT / "src" / f"{slug}.ig.txt"
    if f.exists() and f.read_text(encoding="utf-8").strip():
        text = f.read_text(encoding="utf-8").strip()
    else:  # older issues / the writer forgot: build a plain one from the issue itself
        text = "\n\n".join([
            i["title"],
            i.get("subtitle", "").strip(),
            "العدد كامل في الرابط اللي في البايو 🔗",
            "#جرعة " + TAGS.get(i.get("topic", ""), DEFAULT_TAGS),
        ])
    text = re.sub(r"[٠-٩]", lambda m: str("٠١٢٣٤٥٦٧٨٩".index(m.group())), text)
    text = text.replace(marker(i), "").rstrip()
    text += f"\n\n{marker(i)}"
    tags = re.findall(r"#\S+", text)
    assert len(text) <= 2200, "caption longer than 2200 characters"
    assert len(tags) <= 30, "more than 30 hashtags"
    return text


def alt_text(i):
    return f"غلاف جرعة رقم {i['number']}: {i['title']} — {i.get('subtitle', '')}"[:1000]


def check():
    uid = os.environ["IG_USER_ID"].strip()
    acc = call("GET", uid, fields="username,media_count")
    print(f"account: @{acc.get('username')} · {acc.get('media_count')} posts")
    try:
        lim = call("GET", f"{uid}/content_publishing_limit", fields="config,quota_usage")
        d = (lim.get("data") or [{}])[0]
        print(f"publishing quota used in the last 24h: {d.get('quota_usage')} / {d.get('config', {}).get('quota_total')}")
    except ApiError as e:
        print(f"(could not read the publishing limit: {e})")
    return acc


def already_posted(i):
    uid = os.environ["IG_USER_ID"].strip()
    recent = call("GET", f"{uid}/media", fields="caption,permalink,timestamp", limit=12).get("data", [])
    pat = re.compile(re.escape(marker(i)) + r"(?!\d)")
    for m in recent:
        if pat.search(m.get("caption") or ""):
            return m
    return None


def post(slug, image_url):
    i = issue(slug)
    uid = os.environ["IG_USER_ID"].strip()
    check()
    dup = already_posted(i)
    if dup:
        print(f"already on Instagram: {dup.get('permalink')} — skipping")
        return dup
    cap = caption(slug)
    try:
        c = call("POST", f"{uid}/media", image_url=image_url, caption=cap, alt_text=alt_text(i))
    except ApiError as e:
        if "alt_text" not in str(e.err.get("message", "")):
            raise
        c = call("POST", f"{uid}/media", image_url=image_url, caption=cap)
    cid = c["id"]
    print("container:", cid)
    for _ in range(30):
        st = call("GET", cid, fields="status_code,status").get("status_code")
        print("status:", st)
        if st == "FINISHED":
            break
        if st in ("ERROR", "EXPIRED"):
            raise SystemExit(f"Instagram could not prepare the post (status {st}).")
        time.sleep(5)
    else:
        raise SystemExit("Instagram took too long to prepare the post.")
    pub = call("POST", f"{uid}/media_publish", creation_id=cid)
    info = call("GET", pub["id"], fields="permalink,timestamp")
    print("posted:", info.get("permalink"))
    return info


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if cmd == "check":
            check()
        elif cmd == "caption":
            print(caption(sys.argv[2]))
        elif cmd == "post":
            info = post(sys.argv[2], sys.argv[3])
            out = os.environ.get("GITHUB_OUTPUT")
            if out:
                with open(out, "a") as f:
                    f.write(f"permalink={info.get('permalink', '')}\n")
        else:
            sys.exit(__doc__)
    except ApiError as e:
        hint = explain(e)
        print(f"::error::Instagram API: {e}" + (f" — {hint}" if hint else ""))
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with open(summary, "a", encoding="utf-8") as f:
                f.write(f"**Instagram API error:** {e}\n\n{hint}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
