# نشر انستقرام تلقائي (@jur.3a)

## الإعداد (مرة وحدة)
من الريبو: Settings ← Secrets and variables ← Actions
- **Secrets:** يستخدم `IG_ACCESS_TOKEN` و `IG_USER_ID` الموجودة (حق نشر الأعداد). أو حطوا `INSTAGRAM_ACCESS_TOKEN` و `INSTAGRAM_USER_ID` إذا تبون توكن مختلف.
- **Variables (اختياري):** `IMAGE_BASE_URL` = `https://jur3a.shhhhh.me/`. إذا ما انضاف، تنسحب الصور من `raw.githubusercontent.com`.

## إضافة بوست
1. حطوا الصور في `posts/img/`.
2. انسخوا `posts/_example.yml` باسم جديد بدون `_` (مثلاً `posts/2026-12-03-ramadan.yml`) وعدّلوا:
   - `publish_at`: بتوقيت الرياض، مثل `"2026-12-03 09:00"`.
   - `images`: من صورة لين 10. أكثر من صورة = كاروسيل.
   - `caption`: الحد 2200 حرف.
3. سوّوا commit و push على `main`. الـ Action يشتغل كل ساعة على الدقيقة 5 (مثلاً 09:05)، ينشر اللي جا وقته، وينقل الملف إلى `posts/published/` مع الرابط.

## نشر يدوي أو تجربة
Actions ← Instagram publish ← Run workflow:
- **dry_run** ✔: يطبع وش بينشر بدون ما ينشر شي.
- **post_file**: مثلاً `posts/2026-12-03-ramadan.yml` عشان ينشر الحين بغض النظر عن موعده.

محلياً: `DRY_RUN=1 python3 scripts/publish.py` (يحتاج `pip install pyyaml`).

## شروط الصور
- JPEG بس (`.jpg`).
- النسبة بين 4:5 (طولية) و 1.91:1 (عرضية). المربع 1:1 و 1080×1350 خيارات آمنة.
- الرابط لازم يكون عام. الصور داخل الريبو تصير عامة بعد الـ push (الريبو public).
- إذا فشل بوست، الـ Action يطلع أحمر، والسبب مكتوب في الـ log برسالة انستقرام نفسها.
