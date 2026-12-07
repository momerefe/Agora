/* İç sayfalar için küçük yardımcılar. Sayfa JavaScript olmadan da çalışır. */
(function () {
  // Açık / koyu tema düğmesi. Seçim bu tarayıcıda hatırlanır.
  var root = document.documentElement;
  document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
    var sync = function () { btn.setAttribute('aria-pressed', String(root.dataset.theme === 'dark')); };
    sync();
    btn.addEventListener('click', function () {
      root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem('vos-tema', root.dataset.theme); } catch (e) {}
      sync();
    });
  });
  // Öğrenci seçim yapmadıysa sistem teması değiştiğinde uy.
  try {
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function (e) {
      if (!localStorage.getItem('vos-tema')) root.dataset.theme = e.matches ? 'dark' : 'light';
    });
  } catch (e) {}

  // Telefonda panel bölüm şeridi: açık bölümü görünür yap
  var pnav = document.querySelector('.panel-nav');
  var pcur = pnav && pnav.querySelector('[aria-current="true"]');
  if (pnav && pcur && pnav.scrollWidth > pnav.clientWidth) {
    pnav.scrollLeft = pcur.offsetLeft - pnav.offsetLeft - 16;
  }

  // Erteleme formu: "tarih sonra duyurulacak" seçilince tarih alanları gizlenir
  document.querySelectorAll('form[data-postpone]').forEach(function (form) {
    var sync = function () {
      var picked = form.querySelector('input[name="mode"]:checked');
      form.classList.toggle('is-tbd', !!picked && picked.value === 'belirsiz');
    };
    form.querySelectorAll('input[name="mode"]').forEach(function (r) { r.addEventListener('change', sync); });
    sync();
  });

  // Filtre formları: seçim değişince kendiliğinden uygula
  document.querySelectorAll('form[data-autosubmit] select').forEach(function (sel) {
    sel.addEventListener('change', function () { sel.form.submit(); });
  });

  // Birlik paneli: "Reddedildi" seçilince açıklama alanının adı "Gerekçe" olur
  var statusSel = document.getElementById('id_status');
  var noteLabel = document.querySelector('[data-note-label]');
  if (statusSel && noteLabel) {
    var syncLabel = function () {
      noteLabel.textContent = statusSel.value === 'reddedildi' ? noteLabel.dataset.reject : noteLabel.dataset.default;
    };
    statusSel.addEventListener('change', syncLabel);
    syncLabel();
  }

  // Birlik paneli: hazır yanıtlar metni ve uygun durumu doldurur
  document.querySelectorAll('[data-quick-replies]').forEach(function (box) {
    var area = document.getElementById(box.dataset.quickReplies);
    box.querySelectorAll('button[data-text]').forEach(function (b) {
      b.addEventListener('click', function () {
        area.value = b.dataset.text;
        area.dispatchEvent(new Event('input'));
        var sel = document.getElementById('id_status');
        if (sel && b.dataset.status && sel.querySelector('option[value="' + b.dataset.status + '"]')) {
          sel.value = b.dataset.status;
          sel.dispatchEvent(new Event('change'));
        }
        area.focus();
      });
    });
  });

  // Karakter sayacı: <input maxlength> / <textarea maxlength> + <span data-counter-for="id">
  document.querySelectorAll('[data-counter-for]').forEach(function (out) {
    var field = document.getElementById(out.dataset.counterFor);
    if (!field) return;
    var max = parseInt(field.getAttribute('maxlength'), 10);
    var update = function () {
      out.textContent = field.value.length + '/' + max;
      out.classList.toggle('near', field.value.length > max * 0.9);
    };
    field.addEventListener('input', update);
    update();
  });

  // Fotoğraf önizlemesi
  document.querySelectorAll('[data-photo-drop]').forEach(function (drop) {
    var input = drop.querySelector('input[type=file]');
    var name = drop.querySelector('[data-photo-name]');
    var img = drop.querySelector('img');
    input.addEventListener('change', function () {
      var file = input.files && input.files[0];
      if (!file) return;
      name.textContent = file.name;
      if (img) {
        img.src = URL.createObjectURL(file);
        img.hidden = false;
      }
    });
  });

  // Duyuru formu: "Belirli öğrenciler" seçilince öğrenci seçici açılır
  document.querySelectorAll('[data-audience]').forEach(function (box) {
    var picker = box.querySelector('[data-picker]');
    if (!picker) return;
    var chips = picker.querySelector('[data-chips]');
    var q = picker.querySelector('[data-q]');
    var list = picker.querySelector('[data-results]');
    var count = picker.querySelector('[data-count]');
    var msg = picker.querySelector('[data-msg]');
    var timer = null, results = [], active = -1, seq = 0;

    function sync() {
      var private_ = box.querySelector('input[name=audience]:checked');
      picker.hidden = !(private_ && private_.value === 'ozel');
      count.textContent = chips.children.length;
    }
    box.querySelectorAll('input[name=audience]').forEach(function (r) { r.addEventListener('change', sync); });

    function has(id) { return !!chips.querySelector('input[value="' + id + '"]'); }
    function say(text) { msg.textContent = text || ''; msg.hidden = !text; }

    function add(u) {
      if (has(u.id)) return false;
      var li = document.createElement('li');
      li.className = 'pchip';
      var input = document.createElement('input');
      input.type = 'hidden'; input.name = 'recipients'; input.value = u.id;
      var name = document.createElement('span'); name.textContent = u.name;
      li.appendChild(input); li.appendChild(name);
      if (u.grade) { var g = document.createElement('small'); g.textContent = u.grade; li.appendChild(g); }
      var x = document.createElement('button');
      x.type = 'button'; x.setAttribute('data-remove', ''); x.setAttribute('aria-label', picker.dataset.removeLabel || '×'); x.textContent = '×';
      li.appendChild(x);
      chips.appendChild(li);
      sync();
      return true;
    }
    chips.addEventListener('click', function (e) {
      var b = e.target.closest('[data-remove]');
      if (b) { b.closest('li').remove(); sync(); q.focus(); }
    });

    function close() { list.hidden = true; list.innerHTML = ''; results = []; active = -1; q.removeAttribute('aria-activedescendant'); }
    function render() {
      list.innerHTML = '';
      results.forEach(function (u, i) {
        var li = document.createElement('li');
        li.id = 'pr-' + u.id; li.setAttribute('role', 'option');
        li.className = (i === active ? 'on ' : '') + (has(u.id) ? 'taken' : '');
        var b = document.createElement('b'); b.textContent = u.name;
        var sm = document.createElement('small'); sm.textContent = (u.grade ? u.grade + ' · ' : '') + u.email;
        li.appendChild(b); li.appendChild(sm);
        li.addEventListener('mousedown', function (e) { e.preventDefault(); pick(u); });
        list.appendChild(li);
      });
      list.hidden = !results.length;
      if (active >= 0 && results[active]) q.setAttribute('aria-activedescendant', 'pr-' + results[active].id);
    }
    function pick(u) { add(u); q.value = ''; close(); say(''); q.focus(); }

    function isList(text) {
      var parts = text.split(/[\s,;]+/).filter(Boolean);
      return parts.length > 1 && parts.every(function (t) { return t.indexOf('@') > 0; });
    }
    function search(text, bulk) {
      var my = ++seq;
      fetch(picker.dataset.url + '?q=' + encodeURIComponent(text), { headers: { 'Accept': 'application/json' }, credentials: 'same-origin' })
        .then(function (r) { return r.json(); })
        .then(function (data) {
          if (my !== seq) return;
          if (bulk) {
            var found = data.results.map(function (u) { return u.email; });
            var added = data.results.filter(add).length;
            var missing = text.split(/[\s,;]+/).filter(Boolean).map(function (t) { return t.toLowerCase().replace(/[<>]/g, ''); })
              .filter(function (t) { return found.indexOf(t) < 0; });
            q.value = ''; close();
            say(added + ' ' + (picker.dataset.addedLabel || 'eklendi') + (missing.length ? ' · ' + (picker.dataset.missingLabel || 'bulunamadı') + ': ' + missing.join(', ') : ''));
          } else {
            results = data.results; active = results.length ? 0 : -1; render();
            if (!results.length && text.length >= 2) say(picker.dataset.noneLabel || '');
            else say('');
          }
        });
    }
    q.addEventListener('input', function () {
      clearTimeout(timer);
      var text = q.value.trim();
      if (isList(text)) { close(); return; }
      if (text.length < 2) { close(); say(''); return; }
      timer = setTimeout(function () { search(text, false); }, 200);
    });
    // Yapıştırılan metni panodan oku: tek satırlık kutu alt satırları siler, e-postalar birleşirdi
    q.addEventListener('paste', function (e) {
      var clip = e.clipboardData || window.clipboardData;
      var text = clip ? clip.getData('text').trim() : '';
      if (isList(text)) { e.preventDefault(); search(text, true); }
    });
    q.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown' && results.length) { e.preventDefault(); active = (active + 1) % results.length; render(); }
      else if (e.key === 'ArrowUp' && results.length) { e.preventDefault(); active = (active - 1 + results.length) % results.length; render(); }
      else if (e.key === 'Escape') { close(); }
      else if (e.key === 'Enter') {
        e.preventDefault();  // formu göndermesin
        var t = q.value.trim();
        if (isList(t)) search(t, true);
        else if (active >= 0 && results[active]) pick(results[active]);
      } else if (e.key === 'Backspace' && !q.value && chips.lastElementChild) {
        chips.lastElementChild.remove(); sync();
      }
    });
    q.addEventListener('blur', function () { setTimeout(close, 100); });
    sync();
  });

  // Onay isteyen düğmeler (ör. geri çekme)
  document.querySelectorAll('form[data-confirm]').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      if (!window.confirm(form.dataset.confirm)) e.preventDefault();
    });
  });

  // Gönderilen formun düğmesini kilitle (çift gönderimi önler)
  document.querySelectorAll('form[data-once]').forEach(function (form) {
    form.addEventListener('submit', function () {
      var b = form.querySelector('button[type=submit]');
      if (b) { b.disabled = true; b.dataset.label && (b.textContent = b.dataset.label); }
    });
  });
})();
