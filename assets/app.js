// جرعة — renders the archive (home) and prev/next + more issues (issue pages) from issues.json.
(function () {
  var body = document.body;
  var base = body.getAttribute('data-base') || '';
  var nf = new Intl.NumberFormat('en-US', { useGrouping: false });
  var df;
  try { df = new Intl.DateTimeFormat('ar-SA-u-ca-gregory-nu-latn', { day: 'numeric', month: 'long', year: 'numeric' }); }
  catch (e) { df = new Intl.DateTimeFormat('ar-u-nu-latn', { day: 'numeric', month: 'long', year: 'numeric' }); }
  function n(x) { return nf.format(x); }
  function d(s) { var p = s.split('-'); return df.format(new Date(+p[0], +p[1] - 1, +p[2])); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function href(i) { return base + 'issues/' + i.slug; }
  function card(i) {
    return '<a class="card" href="' + href(i) + '"><span class="badge"' + (i.cover ? ' style="background-image:url(' + base + i.cover + ')"' : '') + '><span>' + n(i.number) + '</span></span><span class="txt">' +
      '<span class="m"><b>' + esc(i.topic) + '</b><span>' + d(i.date) + '</span><span>' + n(i.minutes) + ' دقائق</span></span>' +
      '<h3>' + esc(i.title) + '</h3><p>' + esc(i.subtitle) + '</p></span></a>';
  }

  // View counts from GoatCounter ("goatcounter" in site.json); empty = no counting and no numbers.
  // shortcut: one counter request per visible card (max 10 on home), move to a build-time views.json if traffic grows.
  var gc = '', seen = {};
  // Clean links (/issues/001) and old ones (/issues/001.html) count as one page, keyed on the old path so earlier counts stay.
  function key(p) { return p.replace(/\/index\.html$/, '/').replace(/(\/issues\/[^\/.]+)$/, '$1.html'); }
  function viewsLabel(c) { return c === 1 ? 'مشاهدة وحدة' : c === 2 ? 'مشاهدتين' : c <= 10 ? c + ' مشاهدات' : c + ' مشاهدة'; }
  function addViews(path, el) {
    path = key(path);
    seen[path] = seen[path] || fetch('https://' + gc + '.goatcounter.com/counter/' + encodeURIComponent(path) + '.json')
      .then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
    seen[path].then(function (j) { var c = j ? +String(j.count).replace(/\D/g, '') : 0; if (c) el.insertAdjacentHTML('beforeend', '<span>' + viewsLabel(c) + '</span>'); });
  }
  function views() {
    if (!gc) return;
    [].forEach.call(document.querySelectorAll('a.card:not([data-v])'), function (a) {
      a.setAttribute('data-v', '');
      addViews(new URL(a.href).pathname, a.querySelector('.m'));
    });
  }
  fetch(base + 'site.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (cfg) {
    gc = (cfg.goatcounter || '').trim();
    if (!gc) return;
    window.goatcounter = { path: function (p) { return key(p.split('?')[0]); } };
    var s = document.createElement('script');
    s.async = true; s.src = 'https://gc.zgo.at/count.js';
    s.setAttribute('data-goatcounter', 'https://' + gc + '.goatcounter.com/count');
    document.head.appendChild(s);
    var meta = document.querySelector('.head .meta');
    if (meta && body.getAttribute('data-issue')) addViews(location.pathname, meta);
    views();
  }).catch(function () {});

  fetch(base + 'issues.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (data) {
    var all = data.issues.slice().sort(function (a, b) { return b.number - a.number; });

    var list = document.getElementById('issue-list');
    if (list) {
      var filters = document.getElementById('filters');
      var topics = [];
      all.forEach(function (i) { if (topics.indexOf(i.topic) < 0) topics.push(i.topic); });
      var current = 'الكل', page = 1, PER = 10;
      var pagerEl = document.getElementById('list-pager');
      function pageButtons(total) {
        // 1 … 4 5 6 … 12 (compact when there are many pages)
        var out = [], k;
        for (k = 1; k <= total; k++) {
          if (k === 1 || k === total || Math.abs(k - page) <= 1) out.push(k);
          else if (out[out.length - 1] !== '…') out.push('…');
        }
        return out;
      }
      function draw(scroll) {
        var shown = all.filter(function (i) { return current === 'الكل' || i.topic === current; });
        var pages = Math.max(1, Math.ceil(shown.length / PER));
        if (page > pages) page = pages;
        var slice = shown.slice((page - 1) * PER, page * PER);
        list.innerHTML = slice.length ? slice.map(card).join('') : '<p class="empty">ما فيه أعداد في هذا الموضوع للحين.</p>';
        var c = document.getElementById('count'); if (c) c.textContent = n(all.length) + ' عدد';
        if (pagerEl) {
          pagerEl.hidden = pages < 2;
          pagerEl.innerHTML = pages < 2 ? '' :
            '<button type="button" class="pg-arrow" data-p="' + (page - 1) + '"' + (page === 1 ? ' disabled' : '') + ' aria-label="الصفحة السابقة">→ السابق</button>' +
            '<span class="pg-nums">' + pageButtons(pages).map(function (k) {
              return k === '…' ? '<span class="pg-gap">…</span>' :
                '<button type="button" data-p="' + k + '"' + (k === page ? ' aria-current="page"' : '') + '>' + n(k) + '</button>';
            }).join('') + '</span>' +
            '<button type="button" class="pg-arrow" data-p="' + (page + 1) + '"' + (page === pages ? ' disabled' : '') + ' aria-label="الصفحة التالية">التالي ←</button>';
        }
        views();
        if (scroll) { var top = (filters || list).getBoundingClientRect().top + window.scrollY - 90; window.scrollTo({ top: Math.max(0, top), behavior: 'smooth' }); }
      }
      if (pagerEl) pagerEl.addEventListener('click', function (e) {
        var b = e.target.closest('button[data-p]'); if (!b || b.disabled) return;
        page = +b.getAttribute('data-p'); draw(true);
      });
      if (filters) {
        filters.innerHTML = ['الكل'].concat(topics).map(function (t) {
          return '<button type="button" aria-pressed="' + (t === current) + '">' + esc(t) + '</button>';
        }).join('');
        filters.addEventListener('click', function (e) {
          var b = e.target.closest('button'); if (!b) return;
          current = b.textContent; page = 1;
          [].forEach.call(filters.querySelectorAll('button'), function (x) { x.setAttribute('aria-pressed', String(x === b)); });
          draw();
        });
      }
      draw();
    }

    var cur = +body.getAttribute('data-issue');
    if (cur) {
      var asc = all.slice().reverse();
      var idx = asc.findIndex(function (i) { return i.number === cur; });
      var prev = asc[idx - 1], next = asc[idx + 1];
      var pager = document.getElementById('pager');
      if (pager) {
        pager.innerHTML =
          (prev ? '<a href="' + href(prev) + '"><small>→ العدد السابق</small>' + esc(prev.title) + '</a>' : '<span><small>→ العدد السابق</small>هذا أول عدد</span>') +
          (next ? '<a class="next" href="' + href(next) + '"><small>العدد التالي ←</small>' + esc(next.title) + '</a>' : '<span class="next"><small>العدد التالي ←</small>بكرة الصبح</span>');
      }
      var more = document.getElementById('more');
      if (more) {
        var others = all.filter(function (i) { return i.number !== cur; }).slice(0, 4);
        more.innerHTML = others.length ? others.map(card).join('') : '<p class="empty">هذا أول عدد. الأعداد الجاية بتظهر هنا.</p>';
        views();
      }
    }
  }).catch(function () {
    var list = document.getElementById('issue-list');
    if (list) list.innerHTML = '<p class="empty">ما قدرت أحمّل قائمة الأعداد. حدّثوا الصفحة.</p>';
  });
})();
