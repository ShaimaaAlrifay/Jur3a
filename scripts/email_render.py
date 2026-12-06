#!/usr/bin/env python3
"""The full issue as an email, from the same src/NNN.html the site is built from.

Email clients ignore <style>, grid and flex, so every site component is rewritten as
tables / plain blocks with inline styles. Standard library only.

  python3 scripts/email_render.py [NNN]   -> email-preview/NNN.html + NNN.txt (latest issue if no NNN)
"""
import html, json, os, re, sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from build import ardate  # noqa: E402  (same Arabic date as the site)

INK, MUTED, LINE, ACCENT, TINT = "#111111", "#6B6A66", "#E4E2DC", "#B3261E", "#F3F2EE"
FONT = "Tahoma,'Segoe UI',Arial,sans-serif"
MONO = "Menlo,Consolas,'Courier New',monospace"
INSTAGRAM = "https://www.instagram.com/jur.3a/"
VOID = {"br", "img", "hr", "input", "meta", "link", "source", "wbr"}
P = f"margin:0 0 14px;font-size:16px;line-height:1.9;color:{INK}"
TBL = 'role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"'
E = lambda s: html.escape(s, quote=True)


class Node:
    def __init__(self, tag, attrs=()):
        self.tag, self.a, self.kids = tag, dict(attrs), []

    def has(self, c):
        return c in (self.a.get("class") or "").split()

    def els(self, tag=None, cls=None):
        return [k for k in self.kids if isinstance(k, Node) and (tag is None or k.tag == tag) and (cls is None or k.has(cls))]


class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs)
        self.stack[-1].kids.append(n)
        if tag not in VOID:
            self.stack.append(n)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, d):
        self.stack[-1].kids.append(d)


def parse(src):
    p = Parser()
    p.feed(src)
    p.close()
    return p.root


def raw_text(n):
    return n if isinstance(n, str) else "".join(raw_text(k) for k in n.kids)


def render_body(root, site):
    def inner(n):
        return "".join(r(k) for k in n.kids).strip()

    def table(rows, style=""):
        return f'<table {TBL} style="border-collapse:separate;margin:0 0 14px;{style}">{"".join(rows)}</table>'

    def r(n):
        if isinstance(n, str):
            return E(re.sub(r"\s+", " ", n))
        t = n.tag
        if n.has("divider") or n.has("ms") or n.has("lines") or n.has("stem"):
            return ""
        # inline
        if t == "span" and n.has("en"):
            return f'<span dir="ltr">{inner(n)}</span>'
        if t in ("b", "strong"):
            return f"<b>{inner(n)}</b>"
        if t in ("i", "em"):
            return f"<i>{inner(n)}</i>"
        if t == "br":
            return "<br>"
        if t == "a":
            href = n.a.get("href", "")
            if href and not re.match(r"(https?:|mailto:|#)", href):
                href = f"{site}/issues/{href}"
            return f'<a href="{E(href)}" style="color:{ACCENT};text-decoration:underline">{inner(n)}</a>'
        if t == "code":
            return f'<code dir="ltr" style="font-family:{MONO};font-size:14px;background:{TINT};padding:1px 5px;border-radius:4px">{inner(n)}</code>'
        if t == "small":
            return f'<span style="display:block;font-size:13px;line-height:1.7;color:{MUTED};font-weight:normal">{inner(n)}</span>'
        if t == "span":
            return inner(n)
        # blocks
        if t == "h2":
            return f'<table {TBL} style="margin:0 0 14px"><tr><td style="background:{TINT};border:1px solid {LINE};border-radius:999px;padding:9px 20px;font-size:18px;font-weight:bold;color:{INK}">{inner(n)}</td></tr></table>'
        if t == "h3":
            return f'<p style="margin:0 0 4px;font-size:17px;font-weight:bold;color:{INK}">{inner(n)}</p>'
        if t == "p":
            if n.has("opener"):
                return f'<p style="{P};font-size:18px">{inner(n)}</p>'
            if n.has("question"):
                return f'<p style="{P};font-size:19px;font-weight:bold;line-height:1.8">{inner(n)}</p>'
            if n.has("prompt"):
                return f'<p style="{P};font-size:18px;border-right:3px solid {ACCENT};padding:6px 16px 6px 0">{inner(n)}</p>'
            if n.has("note"):
                return f'<p style="margin:0 0 14px;font-size:13px;line-height:1.8;color:{MUTED};border-top:1px dashed {LINE};padding-top:10px">{inner(n)}</p>'
            if n.has("signoff"):
                return f'<p style="margin:0 0 14px;font-size:15px;line-height:1.9;color:{MUTED}">{inner(n)}</p>'
            return f'<p style="{P}">{inner(n)}</p>'
        if t == "blockquote":
            return f'<div style="border-right:3px solid {ACCENT};padding:4px 16px 4px 0;margin:0 0 14px;font-size:17px;line-height:2;color:{INK}">{inner(n)}</div>'
        if t == "pre":
            code = E(raw_text(n).strip("\n")).replace("\n", "<br>")
            return f'<div dir="ltr" style="background:{INK};color:{TINT};font-family:{MONO};font-size:13px;line-height:1.7;padding:14px 16px;border-radius:10px;white-space:pre-wrap;word-break:break-word;text-align:left;margin:0 0 14px">{code}</div>'
        if t == "ol" and n.has("steps"):
            rows = [f'<tr><td width="42" valign="top" style="padding:0 0 12px 12px"><div style="width:30px;height:30px;line-height:30px;border:1.5px solid {ACCENT};border-radius:50%;color:{ACCENT};text-align:center;font-weight:bold;font-size:15px">{k}</div></td>'
                    f'<td valign="top" style="padding:2px 0 12px;font-size:16px;line-height:1.9;color:{INK}">{inner(li)}</td></tr>'
                    for k, li in enumerate(n.els("li"), 1)]
            return table(rows)
        if t == "ul" and n.has("check"):
            rows = [f'<tr><td width="26" valign="top" style="padding:0 0 10px 10px"><div style="width:14px;height:14px;margin-top:7px;border:1.5px solid {ACCENT};border-radius:4px"></div></td>'
                    f'<td valign="top" style="padding:0 0 10px;font-size:16px;line-height:1.9;color:{INK}">{inner(li)}</td></tr>'
                    for li in n.els("li")]
            return table(rows)
        if t == "ol" and n.has("news"):
            rows = [f'<tr><td width="48" valign="top" style="padding:14px 0 14px 12px;{"border-top:1px solid " + LINE if k > 1 else ""};font-size:30px;line-height:1;font-weight:bold;color:{ACCENT}">{k}</td>'
                    f'<td valign="top" style="padding:14px 0;{"border-top:1px solid " + LINE if k > 1 else ""};font-size:15px;line-height:1.9;color:{INK}">{inner(li)}</td></tr>'
                    for k, li in enumerate(n.els("li"), 1)]
            return table(rows)
        if t in ("ul", "ol"):
            return f'<{t} style="margin:0 0 14px;padding:0 22px 0 0">{inner(n)}</{t}>'
        if t == "li":
            return f'<li style="margin:0 0 6px;font-size:16px;line-height:1.9;color:{INK}">{inner(n)}</li>'
        if t == "div":
            if n.has("block"):
                return f'<div style="margin:0 0 30px">{inner(n)}</div>'
            if n.has("tldr"):
                label = n.els("strong")
                lis = "".join(f'<li style="margin:0 0 4px;font-size:16px;line-height:1.9">{inner(li)}</li>' for ul in n.els("ul") for li in ul.els("li"))
                return (f'<div style="background:{TINT};border:1px solid {LINE};border-radius:12px;padding:16px 20px;margin:0 0 14px">'
                        f'<div style="font-size:13px;font-weight:bold;color:{ACCENT};margin:0 0 4px">{inner(label[0]) if label else "الزبدة"}</div>'
                        f'<ul style="margin:0;padding:0 20px 0 0;color:{INK}">{lis}</ul></div>')
            if n.has("bites"):
                out = []
                for b in n.els("div", "bite"):
                    tag = b.els("span", "tag")
                    rest = "".join(r(k) for k in b.kids if k not in tag)
                    out.append(f'<div style="margin:0 0 16px">'
                               + (f'<span style="display:inline-block;font-size:12px;font-weight:bold;padding:2px 8px;border-radius:6px;border:1px solid {LINE};color:{MUTED};margin:0 0 6px">{inner(tag[0])}</span>' if tag else "")
                               + rest + "</div>")
                return "".join(out)
            if n.has("meter"):
                rows = []
                for row in n.els("div", "row"):
                    label = row.els("span")
                    i = [k for bar in row.els("div", "bar") for k in bar.els("i")]
                    m = re.search(r"width:\s*(\d+(?:\.\d+)?)%", i[0].a.get("style", "")) if i else None
                    pct = float(m.group(1)) if m else 0
                    pct_s = f"{pct:g}%"
                    fill = f'<td width="{pct_s}" style="background:{ACCENT};height:8px;border-radius:99px;font-size:0;line-height:0">&nbsp;</td>' if pct > 0 else ""
                    rest = f'<td style="font-size:0;line-height:0">&nbsp;</td>' if pct < 100 else ""
                    rows.append(f'<tr><td width="110" valign="middle" style="padding:6px 0 6px 10px;font-size:14px;color:{MUTED}">{inner(label[0]) if label else ""}</td>'
                                f'<td valign="middle" style="padding:6px 0"><table {TBL} style="background:{LINE};border-radius:99px"><tr>{fill}{rest}</tr></table></td>'
                                f'<td width="44" valign="middle" dir="ltr" style="padding:6px 10px 6px 0;font-size:13px;color:{MUTED};text-align:left">{pct_s}</td></tr>')
                return table(rows)
            if n.has("say"):
                rows = []
                for k, row in enumerate(n.els("div", "r")):
                    a, b = (row.els("div") + [Node("div"), Node("div")])[:2]
                    top = f"border-top:1px solid {LINE};" if k else ""
                    if row.has("h"):
                        rows.append(f'<tr><td width="50%" valign="top" style="{top}padding:8px 14px;font-size:12px;font-weight:bold;color:{MUTED}">{inner(a)}</td>'
                                    f'<td width="50%" valign="top" style="{top}padding:8px 14px;font-size:12px;font-weight:bold;color:{ACCENT};background:{TINT}">{inner(b)}</td></tr>')
                    else:
                        rows.append(f'<tr><td width="50%" valign="top" style="{top}padding:12px 14px;font-size:15px;line-height:1.8;color:{INK}">{inner(a)}</td>'
                                    f'<td width="50%" valign="top" style="{top}padding:12px 14px;font-size:15px;line-height:1.8;font-weight:bold;color:{INK};background:{TINT}">{inner(b)}</td></tr>')
                return table(rows, f"border:1px solid {LINE};border-radius:12px")
            if n.has("deal"):
                rows = []
                for top in n.els("div", "top"):
                    b, s = top.els("b"), top.els("span")
                    rows.append(f'<tr><td colspan="2" style="background:{TINT};padding:14px 16px"><div style="font-size:18px;font-weight:bold;color:{INK}">{inner(b[0]) if b else ""}</div>'
                                + (f'<div style="font-size:13px;font-weight:bold;color:{ACCENT};margin-top:2px">{inner(s[0])}</div>' if s else "") + "</td></tr>")
                for dl in n.els("dl"):
                    dts, dds = dl.els("dt"), dl.els("dd")
                    for dt, dd in zip(dts, dds):
                        rows.append(f'<tr><td width="90" valign="top" style="border-top:1px solid {LINE};padding:10px 16px 10px 8px;font-size:13px;font-weight:bold;color:{MUTED}">{inner(dt)}</td>'
                                    f'<td valign="top" style="border-top:1px solid {LINE};padding:10px 0 10px 16px;font-size:15px;line-height:1.8;color:{INK}">{inner(dd)}</td></tr>')
                return table(rows, f"border:1px solid {LINE};border-radius:12px")
            if n.has("stack"):
                rows = []
                for k, ring in enumerate(n.els("div", "ring")):
                    key, body = ring.els("span", "k"), ring.els("div")
                    bg = f"background:{TINT};" if k % 2 == 0 else ""
                    top = f"border-top:1px solid {LINE};" if k else ""
                    rows.append(f'<tr><td width="90" valign="top" dir="ltr" style="{bg}{top}padding:14px 16px 14px 8px;font-weight:bold;color:{ACCENT};text-align:right;font-size:15px">{inner(key[0]) if key else ""}</td>'
                                f'<td valign="top" style="{bg}{top}padding:14px 0 14px 16px;font-size:15px;line-height:1.8;color:{INK}">{inner(body[0]) if body else ""}</td></tr>')
                return table(rows, f"border:1px solid {LINE};border-radius:12px")
            if n.has("tree"):
                out = []
                for k, lvl in enumerate(n.els("div", "lvl")):
                    if k:
                        out.append(f'<div style="width:2px;height:14px;background:{ACCENT};margin:0 auto"></div>')
                    cells = []
                    for nd in lvl.els("div", "node"):
                        if nd.has("goal"):
                            st = f"background:{ACCENT};color:#FFFFFF;border:1.5px solid {ACCENT}"
                        elif nd.has("sol"):
                            st = f"border:1.5px dashed {ACCENT};color:{INK}"
                        elif nd.has("exp"):
                            st = f"border:1.5px solid {LINE};color:{INK}"
                        else:
                            st = f"border:1.5px solid {ACCENT};color:{INK}"
                        body = inner(nd)
                        if nd.has("goal"):
                            body = body.replace(f"color:{MUTED}", "color:#FFFFFF")
                        cells.append(f'<td valign="top" style="padding:3px"><div style="{st};border-radius:10px;padding:8px 8px;text-align:center;font-size:14px;line-height:1.6">{body}</div></td>')
                    out.append(f'<table {TBL} style="table-layout:fixed"><tr>{"".join(cells)}</tr></table>')
                return f'<div style="margin:0 0 14px">{"".join(out)}</div>'
            if n.has("mf"):
                out = []
                for d in n.kids:
                    if not isinstance(d, Node):
                        continue
                    myth = d.has("myth")
                    lab = d.els("small")
                    rest = "".join(r(k) for k in d.kids if k not in lab)
                    if myth:
                        rest = rest.replace("<b>", f'<b style="color:{MUTED};text-decoration:line-through">')
                    box = f"border:1px solid {LINE}" if myth else f"background:{TINT}"
                    out.append(f'<div style="{box};border-radius:12px;padding:14px 16px;margin:0 0 10px;font-size:15px;line-height:1.8;color:{INK}">'
                               + (f'<div style="font-size:12px;font-weight:bold;color:{MUTED if myth else ACCENT};margin:0 0 4px">{inner(lab[0])}</div>' if lab else "")
                               + rest + "</div>")
                return f'<div style="margin:0 0 4px">{"".join(out)}</div>'
            if n.has("box"):
                fill = n.has("fill")
                return (f'<div style="{"background:" + TINT if fill else "border:1px solid " + LINE};border-radius:12px;padding:16px 18px 2px;margin:0 0 14px">'
                        f'{inner(n)}</div>')
            if n.has("formula"):
                return f'<div style="font-size:18px;font-weight:bold;text-align:center;padding:14px;border:1px dashed {ACCENT};border-radius:10px;color:{ACCENT};margin:0 0 14px">{inner(n)}</div>'
            if n.has("bignum"):
                num = n.els("span", "n")
                rest = "".join(r(k) for k in n.kids if k not in num)
                return (f'<div style="margin:0 0 14px"><div dir="ltr" style="font-size:56px;line-height:1.1;font-weight:bold;color:{ACCENT};text-align:right;margin:0 0 8px">{inner(num[0]) if num else ""}</div>{rest}</div>')
            if n.has("tags"):
                spans = "".join(f'<span style="display:inline-block;font-size:13px;padding:3px 10px;border-radius:999px;background:{TINT};color:{ACCENT};font-weight:bold;margin:0 0 6px 6px">{inner(s)}</span>' for s in n.els("span"))
                return f'<div style="margin:0 0 10px">{spans}</div>'
            if n.has("tbl-wrap"):
                return inner(n)
            return f"<div>{inner(n)}</div>"
        if n.has("cap"):
            return f'<div style="font-size:12px;font-weight:bold;color:{ACCENT};margin:0 0 8px">{inner(n)}</div>'
        if t == "table":
            plan = n.has("plan")
            rows = []
            for tr in [x for x in n.els() if x.tag == "tr"] + [x for g in n.els() if g.tag in ("thead", "tbody") for x in g.els("tr")]:
                cells = tr.els()
                out = []
                for k, c in enumerate(cells):
                    if c.tag == "th":
                        out.append(f'<th align="right" valign="top" style="background:{TINT};padding:8px 10px;border-bottom:1px solid {LINE};font-size:13px;font-weight:bold;color:{INK};text-align:right">{inner(c)}</th>')
                    else:
                        extra = ";font-weight:bold" if plan and k == 0 else (f";color:{MUTED}" if plan and k == len(cells) - 1 else "")
                        out.append(f'<td valign="top" style="padding:8px 10px;border-bottom:1px solid {LINE};font-size:14px;line-height:1.7;color:{INK}{extra}">{inner(c)}</td>')
                rows.append(f"<tr>{''.join(out)}</tr>")
            return f'<table width="100%" cellpadding="0" cellspacing="0" border="0" style="border-collapse:collapse;margin:0 0 14px">{"".join(rows)}</table>'
        if t in ("dl", "thead", "tbody", "tr"):
            return inner(n)
        if t == "dt":
            return f'<p style="margin:0;font-size:13px;font-weight:bold;color:{MUTED}">{inner(n)}</p>'
        if t == "dd":
            return f'<p style="{P}">{inner(n)}</p>'
        return inner(n)

    blocks = [r(k) for k in root.kids if isinstance(k, Node)]
    return "\n".join(b for b in blocks if b)


def render_text(root):
    def tx(n):
        if isinstance(n, str):
            return re.sub(r"\s+", " ", n)
        if n.has("divider") or n.has("ms") or n.has("lines") or n.has("stem"):
            return ""
        t = n.tag
        if t == "pre":
            return "\n" + raw_text(n).strip("\n") + "\n"
        if t == "br":
            return "\n"
        if t in ("ol", "ul"):
            return "\n" + "".join(f"\n{k}. " + tx(li).strip() if t == "ol" else "\n- " + tx(li).strip()
                                  for k, li in enumerate(n.els("li"), 1)) + "\n"
        body = "".join(tx(k) for k in n.kids)
        if t == "a":
            h = n.a.get("href", "")
            return f"{body} ({h})" if h.startswith("http") and h not in body else body
        if t == "i" and n.a.get("style"):
            m = re.search(r"width:\s*(\d+(?:\.\d+)?)%", n.a["style"])
            return f" {m.group(1)}%" if m else ""
        if t == "h2":
            return f"\n\n■ {body.strip()}\n"
        if t in ("td", "th"):
            return body.strip() + " | "
        if n.has("r") or n.has("ring") or n.has("row"):
            return "\n" + " | ".join(tx(k).strip() for k in n.els()) + "\n"
        if t in ("p", "div", "li", "h3", "blockquote", "tr", "dt", "dd", "table", "small"):
            return "\n" + body.strip() + "\n"
        return body

    s = tx(root)
    s = "\n".join(line.strip() for line in s.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", s).strip()


def button(link):
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 8px"><tr>'
            f'<td style="background:{ACCENT};border-radius:999px"><a href="{E(link)}" style="display:inline-block;padding:12px 24px;font-family:{FONT};font-size:16px;font-weight:bold;color:#FFFFFF;text-decoration:none">اقرأوا الجرعة في الموقع ←</a></td></tr></table>')


def render_issue(issue, site):
    """(subject, html, text) for one issues.json entry. The subject must stay exactly «جرعة #N: TITLE»:
    notify.py uses it to avoid sending the same issue twice through Buttondown."""
    site = site.rstrip("/")
    n, title, topic, sub = issue["number"], issue["title"], issue["topic"], issue["subtitle"]
    subject = f"جرعة #{n}: {title}"
    link = f"{site}/issues/{issue['slug']}"
    src = open(os.path.join(ROOT, "src", f"{issue['slug']}.html"), encoding="utf-8").read()
    root = parse(src)
    meta = f"{ardate(issue['date'])} · {issue['minutes']} دقائق قراءة"
    cover = f'<a href="{E(link)}"><img src="{E(site)}/{E(issue["cover"])}" alt="" width="568" style="display:block;width:100%;max-width:568px;height:auto;border:0;border-radius:12px"></a>' if issue.get("cover") else ""
    parts = [
        f'<div dir="rtl" lang="ar" style="max-width:600px;margin:0 auto;padding:16px;font-family:{FONT};color:{INK};text-align:right;direction:rtl">',
        f'<div style="display:none;max-height:0;overflow:hidden;opacity:0;font-size:1px;line-height:1px;color:#FFFFFF">{E(sub)}</div>',
        cover,
        f'<p style="margin:18px 0 4px;font-size:14px;font-weight:bold;color:{ACCENT}">جرعة #{n} · {E(topic)}</p>',
        f'<h1 style="margin:0 0 8px;font-size:26px;line-height:1.5;color:{INK}">{E(title)}</h1>',
        f'<p style="margin:0 0 8px;font-size:17px;line-height:1.8;color:{MUTED}">{E(sub)}</p>',
        f'<p style="margin:0 0 16px;font-size:13px;color:{MUTED}">{meta}</p>',
        button(link),
        f'<div style="border-top:1px solid {LINE};margin:20px 0 24px;font-size:0;line-height:0">&nbsp;</div>',
        render_body(root, site),
        button(link),
        f'<p style="margin:16px 0 0;font-size:13px;line-height:1.9;color:{MUTED}">جرعة · كل صباح فكرة وحدة تستاهل وقتكم<br>'
        f'<a href="{E(site)}/" style="color:{MUTED}">كل الجرعات</a> · <a href="{INSTAGRAM}" style="color:{MUTED}">انستقرام</a></p>',
        "</div>",
    ]
    out = "\n".join(p for p in parts if p)
    # Buttondown reads the body as Markdown: a blank line or an indented line would break the HTML.
    assert not re.search(r"\n\s*\n|\n[ \t]", out), "email HTML has a blank or indented line"
    text = (f"{subject}\n{sub}\n{meta}\n{link}\n\n{render_text(root)}\n\n"
            f"اقرأوا الجرعة في الموقع: {link}\nكل الجرعات: {site}/\nانستقرام: {INSTAGRAM}\n")
    return subject, out, text


def write_preview(issue, subject, html_body, text):
    d = os.path.join(ROOT, "email-preview")
    os.makedirs(d, exist_ok=True)
    page = f'<!DOCTYPE html>\n<html lang="ar" dir="rtl">\n<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{E(subject)}</title></head>\n<body style="margin:0;background:#FFFFFF">\n{html_body}\n</body>\n</html>\n'
    base = os.path.join(d, issue["slug"])
    open(base + ".html", "w", encoding="utf-8").write(page)
    open(base + ".txt", "w", encoding="utf-8").write(text)
    return base + ".html", base + ".txt"


def site_url():
    return (os.environ.get("SITE_URL") or json.load(open(os.path.join(ROOT, "site.json"), encoding="utf-8")).get("site_url", "")).rstrip("/")


def pick(slug=""):
    issues = json.load(open(os.path.join(ROOT, "issues.json"), encoding="utf-8"))["issues"]
    if slug:
        return next(i for i in issues if i["slug"] == slug.zfill(3))
    return max(issues, key=lambda x: x["number"])


if __name__ == "__main__":
    issue = pick(sys.argv[1] if len(sys.argv) > 1 else "")
    s, h, t = render_issue(issue, site_url())
    for f in write_preview(issue, s, h, t):
        print("wrote", os.path.relpath(f, ROOT))
