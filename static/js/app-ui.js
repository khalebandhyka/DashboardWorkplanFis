/*
 * Komponen UI global (dimuat di index.html):
 *
 * 1) appToast: notifikasi hasil aksi (kanan atas, satu baris, bisa ditutup).
 *   appToast('Data berhasil disimpan.');            // sukses
 *   appToast('Gagal menyimpan.', 'error');          // gagal
 *   appToast.next('Draft disimpan.'); location.reload();
 *     -> pesan ditampilkan setelah halaman dimuat ulang (toast biasa ikut hilang saat reload).
 *
 * 2) appConfirm: dialog konfirmasi sebelum aksi. Mengembalikan Promise<boolean>.
 *   appConfirm({ title: 'Hapus role?', text: '...', confirmText: 'Hapus', danger: true })
 *     .then(function (ok) { if (ok) ... });
 */
(function () {
  var KEY = 'app-toast';
  var current = null;

  function show(message, type) {
    if (!message) return;
    var isError = type === 'error';
    if (current) current.remove();

    var el = document.createElement('div');
    el.className = 'app-toast' + (isError ? ' is-error' : '');
    el.setAttribute('role', isError ? 'alert' : 'status');

    var icon = document.createElement('i');
    icon.className = 'fas ' + (isError ? 'fa-exclamation-circle' : 'fa-check-circle');
    icon.setAttribute('aria-hidden', 'true');
    var msg = document.createElement('span');
    msg.className = 'app-toast-msg';
    msg.textContent = message;
    var close = document.createElement('button');
    close.type = 'button';
    close.className = 'app-toast-close';
    close.setAttribute('aria-label', 'Tutup notifikasi');
    close.innerHTML = '&times;';

    el.appendChild(icon);
    el.appendChild(msg);
    el.appendChild(close);
    document.body.appendChild(el);
    current = el;

    var timer;
    function hide() {
      clearTimeout(timer);
      el.classList.remove('is-shown');
      setTimeout(function () { el.remove(); if (current === el) current = null; }, 200);
    }
    close.addEventListener('click', hide);
    // Pesan gagal ditahan lebih lama dan tidak hilang selama kursor di atasnya
    var delay = isError ? 6000 : 4000;
    timer = setTimeout(hide, delay);
    el.addEventListener('mouseenter', function () { clearTimeout(timer); });
    el.addEventListener('mouseleave', function () { timer = setTimeout(hide, 2000); });
    requestAnimationFrame(function () { el.classList.add('is-shown'); });
  }

  show.next = function (message, type) {
    try { sessionStorage.setItem(KEY, JSON.stringify({ m: message, t: type || 'success' })); } catch (e) {}
  };

  document.addEventListener('DOMContentLoaded', function () {
    try {
      var p = JSON.parse(sessionStorage.getItem(KEY) || 'null');
      sessionStorage.removeItem(KEY);
      if (p) show(p.m, p.t);
    } catch (e) {}
  });

  window.appToast = show;
})();

(function () {
  var seq = 0;

  window.appConfirm = function (opts) {
    opts = opts || {};
    return new Promise(function (resolve) {
      var id = 'app-confirm-' + (++seq);
      var prevFocus = document.activeElement;
      var danger = !!opts.danger;

      var wrap = document.createElement('div');
      wrap.className = 'app-confirm';
      var box = document.createElement('div');
      box.className = 'app-confirm-box';
      box.setAttribute('role', 'alertdialog');
      box.setAttribute('aria-modal', 'true');
      box.setAttribute('aria-labelledby', id + '-title');
      box.setAttribute('aria-describedby', id + '-text');

      var body = document.createElement('div');
      body.className = 'app-confirm-body';
      var title = document.createElement('h2');
      title.className = 'app-confirm-title';
      title.id = id + '-title';
      title.textContent = opts.title || 'Lanjutkan?';
      var text = document.createElement('p');
      text.className = 'app-confirm-text';
      text.id = id + '-text';
      text.textContent = opts.text || '';
      body.appendChild(title);
      body.appendChild(text);

      var actions = document.createElement('div');
      actions.className = 'app-confirm-actions';
      var cancel = document.createElement('button');
      cancel.type = 'button';
      cancel.className = 'btn btn-light border';
      cancel.textContent = opts.cancelText || 'Batal';
      var ok = document.createElement('button');
      ok.type = 'button';
      ok.className = 'btn ' + (danger ? 'btn-danger' : 'btn-primary');
      ok.textContent = opts.confirmText || 'Ya, lanjutkan';
      actions.appendChild(cancel);
      actions.appendChild(ok);

      box.appendChild(body);
      box.appendChild(actions);
      wrap.appendChild(box);
      document.body.appendChild(wrap);

      // Modal Bootstrap di bawahnya merebut fokus (enforceFocus); hentikan agar fokus tetap di dialog ini
      wrap.addEventListener('focusin', function (e) { e.stopPropagation(); });

      function done(value) {
        document.removeEventListener('keydown', onKey, true);
        wrap.classList.remove('is-shown');
        setTimeout(function () { wrap.remove(); }, 150);
        if (prevFocus && prevFocus.focus) prevFocus.focus();
        resolve(value);
      }
      function onKey(e) {
        if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); done(false); }
        else if (e.key === 'Tab') {  // fokus berputar di dua tombol saja
          e.preventDefault();
          (document.activeElement === ok ? cancel : ok).focus();
        }
      }
      cancel.addEventListener('click', function () { done(false); });
      ok.addEventListener('click', function () { done(true); });
      wrap.addEventListener('mousedown', function (e) { if (e.target === wrap) done(false); });
      document.addEventListener('keydown', onKey, true);

      requestAnimationFrame(function () { wrap.classList.add('is-shown'); });
      // Aksi berbahaya: fokus awal di Batal agar Enter tidak langsung menghapus
      (danger ? cancel : ok).focus();
    });
  };
})();
