#!/usr/bin/env python3
"""Checks that an issue speaks to its readers in the plural (they are men and women): no feminine, no singular.

  python3 scripts/check_voice.py 038     one issue
  python3 scripts/check_voice.py --all   every issue

Looks at src/NNN.html (except blockquote / pre / code, where quotes and poetry live), src/NNN.ig.txt,
and title / subtitle / subtitle_html / keyword in issues.json. Exit 1 with the words it found.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARKS = re.compile("[ً-ْٰـ]")  # tashkeel + tatweel
KASRA = "ِ"
WORD = re.compile(r"[ء-يً-ْٰـ]+")

# nouns on the same pattern as feminine verbs (تـ…ـين)
NOUNS = {"تمارين", "تمرين", "تخزين", "تحسين", "تعيين", "تدوين", "تأمين", "تكوين", "تسعين", "تلوين", "تزيين", "تطمين",
         "تدشين", "تحصين", "تقنين", "تضمين", "ترسين", "تخمين", "تعجين", "تبيين", "تمكين", "تسكين", "توطين", "تلقين", "تدخين",
         "تعدين", "تموين", "تهوين", "تفنين", "تسخين", "تحيين", "تثمين", "تبطين", "تخشين", "تليين", "تنين"}
FEM_IMPERATIVE = {"جربي", "اكتبي", "خلي", "سوي", "شوفي", "وقفي", "طبقي", "حدثي", "ابدئي", "ابدي", "اقرئي", "اقري", "روحي",
                  "قولي", "اسألي", "تأكدي", "فكري", "اختاري", "ارجعي", "شاركي", "تابعي", "ركزي", "اعرفي", "اسمعي", "لاحظي",
                  "انتبهي", "حطي", "خذي", "افتحي", "جهزي", "اسألي", "تخيلي", "راجعي", "احسبي", "اكتشفي", "استمتعي", "نامي",
                  "امشي", "كلي", "اشربي", "تنفسي", "اهتمي", "قيسي", "ادخلي", "اطلبي", "استخدمي", "اتركي", "انسي"}  # not غيري: also «غيري» = others than me
# only in title / subtitle / caption: singular address
SINGULAR = {"لك", "وقتك", "شغلك", "عندك", "يومك", "نفسك", "جرب", "اكتب", "اقرأ", "طبق", "خلك"}


def plain(w):
    return MARKS.sub("", w)


def scan(text, singular=False):
    """Words in text that address a woman (or, with singular=True, one person)."""
    found = []
    text = text.replace("ـ", "")
    for raw in WORD.findall(text):
        w = plain(raw)
        stem = re.sub(r"^[وف]", "", w)
        if w == "أنت" and KASRA in raw:                     # أنتِ
            found.append(raw)
        elif raw.endswith("ك" + KASRA) and w != "احك":     # يومكِ (احكِ is a verb)
            found.append(raw)
        elif re.fullmatch(r"(?:[وف]?[بل]?)ت[ء-ي]{2,}ين", w) and not w.endswith("يين") \
                and re.sub(r"^[وف]?[بل]?", "", w) not in NOUNS:  # يين: تنفيذيين is a plural adjective
            found.append(raw)                              # تقدرين، تجربين
        elif w in FEM_IMPERATIVE or stem in FEM_IMPERATIVE:
            found.append(raw)                              # جرّبي، وخلّي
        elif singular and (w in SINGULAR or stem in SINGULAR or re.sub(r"^[وف]?[لب]", "", w) in SINGULAR):  # لشغلك
            found.append(raw)                              # وقتك، جرّب
    return found


def body_text(src):
    src = re.sub(r"<(blockquote|pre|code)\b.*?</\1>", " ", src, flags=re.S)
    return re.sub(r"<[^>]+>", " ", src)


def problems(issue):
    out = []
    slug = issue["slug"]
    for field in ("title", "subtitle", "subtitle_html", "keyword"):
        if issue.get(field):
            words = scan(re.sub(r"<[^>]+>", " ", issue[field]), singular=field != "keyword")
            out += [f"{slug} issues.json {field}: {w}" for w in words]
    f = os.path.join(ROOT, "src", f"{slug}.html")
    if os.path.exists(f):
        out += [f"{slug} src/{slug}.html: {w}" for w in scan(body_text(open(f, encoding="utf-8").read()))]
    f = os.path.join(ROOT, "src", f"{slug}.ig.txt")
    if os.path.exists(f):
        out += [f"{slug} src/{slug}.ig.txt: {w}" for w in scan(open(f, encoding="utf-8").read(), singular=True)]
    return out


def main(args):
    issues = json.load(open(os.path.join(ROOT, "issues.json"), encoding="utf-8"))["issues"]
    if args == ["--all"]:
        chosen = issues
    elif args:
        chosen = [i for i in issues if i["slug"] in {a.zfill(3) for a in args}]
        if not chosen:
            sys.exit(f"no issue {' '.join(args)} in issues.json")
    else:
        sys.exit(__doc__)
    found = [p for i in chosen for p in problems(i)]
    if found:
        print("خطاب مؤنث أو مفرد. القرّاء رجال ونساء، فالمخاطبة بالجمع (تقدرون، جرّبوا، وقتكم):")
        print("\n".join("  " + p for p in found))
        return 1
    print(f"✓ صيغة المخاطبة سليمة ({len(chosen)} جرعة)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
