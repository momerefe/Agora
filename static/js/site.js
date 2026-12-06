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
