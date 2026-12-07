# جرعة · نشرة يومية

موقع ثابت (HTML/CSS/JS) بدون أي سيرفر أو قاعدة بيانات. كل عدد صفحة HTML، والأرشيف يقرأ من `issues.json`.

## هيكل المشروع

```
index.html            الصفحة الرئيسية (الأرشيف + الفلاتر)، تقرأ issues.json
issues.json           قائمة الأعداد (رقم، تاريخ، موضوع، عنوان، الكلمة، الغلاف…)
issues/NNN.html       صفحات الأعداد الجاهزة (ناتج build.py)
src/NNN.html          محتوى كل عدد فقط (الجسم)، هذا اللي تعدلون عليه
build.py              يركّب src/ + issues.json داخل القالب ويطلع issues/
art.py                رسومات SVG قديمة (احتياط، ما تُستخدم مع صور الأغلفة)
assets/style.css      الهوية كاملة (ألوان، خطوط، مكونات الأقسام)
assets/app.js         يرسم الأرشيف والتنقل بين الأعداد من issues.json
assets/fonts/         الخطوط (Amiri, Readex Pro, Noto Naskh Arabic) مستضافة محلياً
assets/covers/        صورة هيدر لكل موضوع
scripts/notify.py     يرسل آخر جرعة كاملة بالإيميل (Buttondown، وGmail احتياط)
scripts/email_render.py  يحوّل src/NNN.html لإيميل كامل
scripts/check_voice.py   يفحص إن المخاطبة بالجمع
.github/workflows/    daily-issue.yml ينشر العدد ويرسله؛ notify.yml للإرسال اليدوي بس (الدمج ما يرسل شي)
prompts/daily-issue.md  البرومبت اللي يكتب العدد اليومي (للأتمتة)
```

## تشغيله محلياً

```bash
python3 build.py               # يبني كل الأعداد من src/
python3 -m http.server 8000    # افتحوا http://localhost:8000
```

> لازم سيرفر محلي (مو فتح الملف مباشرة) لأن الصفحات تقرأ issues.json.

## إضافة عدد يدوياً

1. أنشئوا `src/012.html` (انسخوا عدد من نفس الموضوع وعدلوا المحتوى).
2. أضيفوا سطر في `issues.json` (number, slug, date, topic, minutes, keyword, title, subtitle, cover).
3. `python3 build.py`

عناوين الأقسام اكتبوها `<h2>العنوان</h2>` في src، وbuild.py يحولها لشريط مع أيقونة تلقائياً (قائمة الأيقونات في `ICONS` داخل build.py).

## النشر على دومينكم (Vercel أو Netlify أو GitHub Pages)

**الطريقة المقترحة: GitHub + Vercel**

1. ارفعوا المجلد كـ repo على GitHub (branch اسمه `main`).
2. في [vercel.com](https://vercel.com): Add New Project ← اختاروا الـ repo ← Framework: **Other**، بدون build command، Output: الجذر `.`
3. Settings ← Domains ← أضيفوا مثلاً `jur3a.yourdomain.com`، وحطوا سجل الـ DNS اللي يعطيكم إياه Vercel عند مزود الدومين (غالباً CNAME إلى `cname.vercel-dns.com`).
4. أي push على main ينشر تلقائياً خلال ثواني.

> ملاحظة: issues/ مبنية وموجودة في الـ repo، فما يحتاج Vercel يشغّل Python. شغّلوا build.py قبل كل push.

## الإيميل التلقائي

### الطريقة 1: من إيميلكم في Gmail (الأسهل)
1. فعّلوا التحقق بخطوتين في حساب Google: myaccount.google.com ← Security ← 2-Step Verification.
2. افتحوا myaccount.google.com/apppasswords وأنشئوا App Password باسم «جرعة»، وانسخوا الـ 16 حرف.
3. في GitHub repo ← Settings ← Secrets and variables ← Actions:
   - **Secret:** `SMTP_PASSWORD` = الـ App Password
   - **Variables:** `SMTP_USER` = إيميلكم في Gmail · `EMAIL_TO` = الإيميلات اللي تبون ترسلون لها مفصولة بفاصلة · `SITE_URL` = رابط الموقع
4. جربوه من تبويب Actions ← Email new issue ← Run workflow.

الإيميل يطلع باسم «جرعة» من إيميلكم، والمستلمين في BCC فما أحد يشوف إيميل الثاني. حد Gmail تقريباً 500 مستلم باليوم.

### الطريقة 2: من دومينكم (Resend)
سجلوا في resend.com، وثّقوا الدومين، وحطوا `RESEND_API_KEY` كـ secret و`EMAIL_FROM` = `جرعة <hello@yourdomain.com>` كـ variable، مع `EMAIL_TO` و`SITE_URL`. لو `SMTP_USER` موجود، يستخدم Gmail أولاً.

### الإيميل الكامل (مصدر واحد)
الإيميل يحمل الجرعة كاملة، مو بس العنوان والرابط. `scripts/email_render.py` يقرأ نفس `src/NNN.html` اللي يبني منه `build.py` صفحة الموقع، ويحوّل كل مكوّن (الخطوات، الجداول، الأشرطة، الشجرة…) لشكل تقرأه برامج الإيميل (جداول وستايل مضمّن). يعني أي تعديل على الجرعة يوصل للموقع والإيميل مع بعض.

- **معاينة بدون إرسال:** `DRY_RUN=1 python3 scripts/notify.py` (أو `ISSUE=037` لجرعة معيّنة). يكتب `email-preview/NNN.html` و`NNN.txt` ويطبع «DRY RUN, nothing sent».
- **إيميل تجريبي لكم بس:** Actions ← Email new issue ← Run workflow، واكتبوا إيميلكم في `test_to` (ورقم الجرعة في `issue` لو تبون غير آخر وحدة). يوصل نسخة وحدة عن طريق Gmail وعنوانها يبدأ بـ «[تجربة]»، وما يلمس Buttondown ولا المشتركين.
- عنوان الإيميل يبقى «جرعة #N: العنوان» بالضبط، لأن Buttondown يعتمد عليه عشان ما يرسل نفس الجرعة مرتين.

## صيغة المخاطبة

القرّاء رجال ونساء، فالمخاطبة دايماً بالجمع: تقدرون، جرّبوا، خلّوا، وقتكم، يومكم. بدون مؤنث (تقدرين، جرّبي، يومكِ، أنتِ) وبدون مفرد (تقدر، جرّب، وقتك، لك). الاقتباسات والشعر داخل `<blockquote>` مستثناة.

`python3 scripts/check_voice.py 038` يفحص جرعة وحدة، و`--all` يفحص كل الجرعات: النص في src، وكابشن انستقرام، والعنوان والوصف والكلمة في issues.json. لو لقى شي يطلع بالكلمات ويوقف. الـ workflow اليومي يشغّله قبل النشر، فأي جرعة فيها مؤنث أو مفرد ما تنتشر ويوصلكم إيميل الفشل. و`build.py` يطبع تحذير بس.

## أتمتة كتابة العدد اليومي

البرومبت الكامل في `prompts/daily-issue.md`. أي وكيل ذكاء اصطناعي (مثل مهمة مجدولة في Claude) يقدر يشغله كل يوم: يقرأ issues.json، يختار الموضوع، يبحث، يكتب `src/NNN.html`، يحدّث issues.json، يشغّل build.py، ويسوي commit + push على main. والباقي (النشر والإيميل) يصير تلقائياً.

## النشر التلقائي في إنستقرام (@jur.3a)

كل يوم بعد ما ينتشر العدد، يشتغل workflow اسمه **Instagram** وينزّل بوست واحد الساعة 8 الصبح بتوقيت الرياض:
- **الصورة:** 1080×1350 بنفس تصميم «شاركوها كصورة» في الموقع (الغلاف والكلمة والوصف). تنحفظ في `assets/ig/NNN.jpg`.
- **الكابشن:** يكتبه Claude مع العدد في `src/NNN.ig.txt`. وإذا ما لقاه، يسوي كابشن بسيط من العنوان والوصف. في آخر كل كابشن يكون «جرعة #N»، وبهذا السطر يعرف إن العدد انتشر قبل، فما ينشره مرتين.
- **النشر:** عن طريق Instagram Graph API الرسمي (graph.facebook.com)، من تطبيق Jur3a Publisher في Meta.

**الإعداد (مرة وحدة):** في GitHub ← Settings ← Secrets and variables ← Actions، أضيفوا:
- `IG_USER_ID`: رقم حساب إنستقرام (17841436904628702)
- `IG_ACCESS_TOKEN`: توكن الـ System User اسمه jur3a-publisher. تولّدونه من Meta Business Settings ← System users ← Generate token، بصلاحيات instagram_basic و instagram_content_publish و pages_show_list و pages_read_engagement و business_management، ومدته Never. هذا التوكن ما ينتهي، إلا إذا ألغيتوه أو تغيّرت صلاحيات الحساب.

**تجربة بدون نشر:** Actions ← Instagram ← Run workflow، وفعّلوا `dry_run`. يتأكد من التوكن ويسوي الصورة والكابشن ويحطهم في Artifacts، وما ينشر شيء.

**إعادة النشر لو فشل:** Actions ← Instagram ← Run workflow، وفعّلوا `now`. وإذا تبون عدد معيّن، اكتبوا رقمه في `slug` (مثل 032).

**لو فشل:** يوصلكم إيميل «⚠️ جرعة: فشل نشر إنستقرام» فيه رابط السجل. الموقع والإيميل ما يتأثرون أبدًا. وإذا كان الخطأ رقمه 190، معناه التوكن انلغى، فولّدوا توكن جديد وحدّثوا السر.

**إيقافه:** Actions ← Instagram ← «…» ← Disable workflow. أو احذفوا السر `IG_ACCESS_TOKEN`، وبكذا يتخطّاه بهدوء.

## الهوية

- الألوان: أسود وأبيض ورقي + أحمر `#B3261E` من صور الأغلفة (الداكن `#E5604F`). كلها tokens في أول style.css.
- الخطوط: Amiri Bold (كلمة الغلاف والشعار)، Readex Pro (العناوين والواجهة)، Noto Naskh Arabic (نص المقالات).
- الأرقام دائماً 0-9، والخطاب بصيغة الجمع.
# Jur3a

## الاشتراك واقتراح المواضيع

الصفحة الرئيسية وكل عدد فيها صندوق اشتراك وصندوق «اقترحوا علينا موضوع». الإعدادات كلها في `site.json`، وأي قيمة فاضية تخفي صندوقها:

```json
{ "buttondown_username": "jur3a", "suggest_formsubmit": "الـalias من FormSubmit" }
```

**الاشتراك (Buttondown):**
1. سووا حساب مجاني في buttondown.com (مجاني حتى 100 مشترك) وحطوا الـusername في `site.json`.
2. من Settings → API انسخوا المفتاح، وحطوه في GitHub → Settings → Secrets and variables → Actions كـ secret باسم `BUTTONDOWN_API_KEY`.
3. خلاص: كل ما ينشر عدد جديد، الـAction يرسله لكل المشتركين عن طريق Buttondown. ما تحتاجون `EMAIL_TO` بعدها (Gmail يبقى احتياطي إذا شلتوا المفتاح).
4. المواضيع اللي يختارها المشترك تنحفظ في Buttondown كـ metadata باسم `interests`.

**عدد المشاهدات (GoatCounter):** سووا حساب مجاني في goatcounter.com، وحطوا الـcode حقكم (مثلاً `jur3a` من `jur3a.goatcounter.com`) في `"goatcounter"` داخل `site.json`. بعدها من Settings فعّلوا «Allow adding visitor counts on your website»، عشان يظهر عدد المشاهدات على بطاقة كل عدد وتحت عنوانه. لو القيمة فاضية، ما ينحسب شيء وما يظهر أي رقم.

**الاقتراحات (FormSubmit):** أول اقتراح يوصلكم إيميل تفعيل من FormSubmit؛ فعّلوه، وخذوا الـalias العشوائي من لوحتهم وحطوه في `suggest_formsubmit` عشان إيميلكم ما يظهر في كود الصفحة.
