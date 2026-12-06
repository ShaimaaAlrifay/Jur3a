/* جرعة — subscribe + suggestion boxes. Config lives in site.json; an empty value hides its box. */
(function () {
  var base = document.body.getAttribute('data-base') || '';
  function done(form, msg, ok) {
    var p = form.parentNode.querySelector('.join-msg');
    p.textContent = msg; p.className = 'join-msg ' + (ok ? 'ok' : 'err');
  }
  fetch(base + 'site.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (cfg) {
    var bd = (cfg.buttondown_username || '').trim();
    var fs = (cfg.suggest_formsubmit || '').trim();
    var navSub = document.querySelector('.nav-sub');
    if (navSub && !bd) navSub.hidden = true;

    if (bd) {
      var sub = document.getElementById('subscribe');
      var f = sub.querySelector('form');
      f.action = 'https://buttondown.com/api/emails/embed-subscribe/' + encodeURIComponent(bd);
      sub.hidden = false;
      if (navSub) navSub.addEventListener('click', function (e) {
        e.preventDefault();
        sub.scrollIntoView({ behavior: 'smooth', block: 'center' });
        f.querySelector('input[type=email]').focus({ preventScroll: true });
      });
      // Native POST to Buttondown in a new tab (form has target="_blank"), so Buttondown can show
      // its CAPTCHA / error page instead of the request failing silently behind a no-cors fetch.
      f.addEventListener('submit', function () {
        var inp = f.querySelector('.join-interests');
        if (inp) inp.value = inp.value.replace(/\s+/g, ' ').trim().slice(0, 200);
        done(f, 'كمّلوا الاشتراك في الصفحة اللي انفتحت، وبعدها راجعوا بريدكم وأكّدوا (ولو ما لقيتوا الرسالة شيّكوا على Spam).', true);
        setTimeout(function () { f.reset(); }, 500);
      });
    }

    var sg = document.getElementById('suggest');
    if (fs && sg) {
      var g = sg.querySelector('form');
      sg.hidden = false;
      g.addEventListener('submit', function (e) {
        e.preventDefault();
        if (g._honey.value) return;
        var b = g.querySelector('button'); b.disabled = true;
        done(g, 'جاري الإرسال…', true);
        fetch('https://formsubmit.co/ajax/' + encodeURIComponent(fs), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
          body: JSON.stringify({
            _subject: 'جرعة — اقتراح موضوع: ' + g.topic.value.trim().slice(0, 60),
            _template: 'table', _captcha: 'false',
            'الموضوع': g.topic.value.trim(), 'السبب': g.why.value.trim(),
            email: g.email.value.trim() || '—', 'الصفحة': location.pathname
          })
        }).then(function (r) { return r.json(); }).then(function (j) {
          if (String(j.success) !== 'true') throw 0;
          g.reset(); done(g, 'وصلنا اقتراحكم، شكراً لكم 🌱', true);
        }).catch(function () {
          done(g, 'ما قدرنا نرسل الاقتراح الحين، جربوا بعد شوي.', false);
        }).then(function () { b.disabled = false; });
      });
    }
  }).catch(function () {});
})();
