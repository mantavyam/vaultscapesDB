// Vaultscapes site behaviour: the home cover's ASCII field, and the notice shown before a link opens the Vault.
(function () {
  // Static ASCII field, the same one as on the notes cover: dense toward the right, clear behind the headline.
  var RAMP = ' .·:-=+*#%@';
  function field(c) {
    var r = c.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (!r.width) return;
    c.width = Math.round(r.width * dpr); c.height = Math.round(r.height * dpr);
    var g = c.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, r.width, r.height);
    var cw = 10, ch = 15, cols = Math.ceil(r.width / cw), rows = Math.ceil(r.height / ch), narrow = r.width < 720;
    g.font = '500 11px "JetBrains Mono", monospace'; g.textBaseline = 'top';
    for (var y = 0; y < rows; y++) for (var x = 0; x < cols; x++) {
      var u = x / cols, v = y / rows;
      var n = Math.sin(u * 7.1 + Math.cos(v * 3.3) * 1.7) * Math.cos(v * 5.2 - u * 2.4) + 0.55 * Math.sin((u + v) * 11.0 + 1.3);
      var w = Math.min(1, Math.max(0, (u * (narrow ? 0.7 : 0.95) + v * 0.4) - (narrow ? 0.55 : 0.6)) * 1.9);
      if (v > 0.76) w *= Math.max(0, 1 - (v - 0.76) / 0.08);          // keep the KPI row clear
      var d = (n * 0.5 + 0.5) * w;
      if (d < 0.08) continue;
      g.fillStyle = 'rgba(255,255,255,' + (0.14 + d * 0.42).toFixed(3) + ')';
      g.fillText(RAMP[Math.min(RAMP.length - 1, Math.floor(d * RAMP.length))], x * cw, y * ch);
    }
  }
  function fields() { document.querySelectorAll('canvas.field').forEach(field); }
  var tm;
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fields); else window.addEventListener('load', fields);
  window.addEventListener('resize', function () { clearTimeout(tm); tm = setTimeout(fields, 120); });

  // Links marked data-vault go to the Vault: show a short notice first, then follow the link.
  var t;
  document.addEventListener('click', function (ev) {
    var a = ev.target.closest && ev.target.closest('a[data-vault]');
    if (!a || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.button !== 0) return;
    ev.preventDefault();
    if (!t) { t = document.createElement('div'); t.className = 'vs-toast'; t.setAttribute('role', 'status'); document.body.appendChild(t); }
    t.innerHTML = '<b>Visual lab not yet available</b>' + (a.dataset.msg || 'Taking you to this subject’s resource page on the Vault…');
    requestAnimationFrame(function () { t.classList.add('on'); });
    setTimeout(function () { location.href = a.href; }, 1700);
  });
})();
