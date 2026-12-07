// Vaultscapes site behaviour: the IKB covers' ASCII breathing field, and the notice shown before a link opens the Vault.
(function () {
  /* ASCII breathing field, after guizang-ppt-skill's Swiss template (MIT, op7418): a sin/cos noise field drives
     which characters show, drawn white on IKB with mix-blend-mode:screen. Runs on canvas.field (site covers) and,
     on screen only, canvas.ascii-bg (note covers; their print script draws a static field for the PDF). */
  var PALETTE = '   ...:::---+++***◦◦••▢▣', CELL = 16, FONT = 13;
  var still = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var cvs = [].slice.call(document.querySelectorAll('canvas.field, canvas.ascii-bg'));
  var printing = false, raf = 0, t0 = performance.now(), visible = new Set();

  function setup(c) {
    var r = c.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (r.width < 4 || r.height < 4) return;
    c.width = Math.round(r.width * dpr); c.height = Math.round(r.height * dpr);
    var g = c.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.font = '500 ' + FONT + 'px "JetBrains Mono", ui-monospace, monospace'; g.textBaseline = 'top';
    c.__g = g; c.__w = r.width; c.__h = r.height;
  }
  function draw(c, t) {
    var g = c.__g; if (!g) return;
    var w = c.__w, h = c.__h, cols = Math.ceil(w / CELL), rows = Math.ceil(h / CELL);
    g.clearRect(0, 0, w, h);
    for (var y = 0; y < rows; y++) for (var x = 0; x < cols; x++) {
      var n = (Math.sin(x * 0.18 + t) + Math.sin(y * 0.24 - t * 0.7) + Math.sin((x + y) * 0.12 + t * 0.45) +
               Math.sin(Math.hypot(x - cols * 0.5, y - rows * 0.5) * 0.16 - t * 0.55)) / 4;
      var v = (n + 1) / 2;
      if (v < 0.22) continue;
      var ch = PALETTE[Math.min(PALETTE.length - 1, Math.floor(v * PALETTE.length))];
      if (ch === ' ') continue;
      g.fillStyle = 'rgba(255,255,255,' + (0.08 + (v - 0.22) * 0.55).toFixed(3) + ')';
      g.fillText(ch, x * CELL, y * CELL);
    }
  }
  function tick(now) {
    raf = 0;
    if (printing || document.hidden) return;
    var t = (now - t0) / 1000 * 0.55;
    visible.forEach(function (c) { draw(c, t); });
    if (visible.size) raf = requestAnimationFrame(tick);
  }
  function run() { if (!still && !raf && !printing) raf = requestAnimationFrame(tick); }
  function frame() { cvs.forEach(function (c) { setup(c); draw(c, 1.2); }); }

  if (cvs.length) {
    cvs.forEach(function (c) { c.classList.add('live'); });
    var ready = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
    ready.then(function () {
      frame();
      if (still) return;
      if ('IntersectionObserver' in window) {
        var io = new IntersectionObserver(function (es) {
          es.forEach(function (e) { e.isIntersecting ? visible.add(e.target) : visible.delete(e.target); });
          run();
        });
        cvs.forEach(function (c) { io.observe(c); });
      } else { cvs.forEach(function (c) { visible.add(c); }); run(); }
    });
    var rt;
    addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(function () { if (!printing) frame(); }, 120); }, { passive: true });
    document.addEventListener('visibilitychange', run);
    // printing a note: stop and hand the cover canvas back to the note's own static print field
    addEventListener('beforeprint', function () { printing = true; if (raf) cancelAnimationFrame(raf); raf = 0; });
    addEventListener('afterprint', function () { printing = false; frame(); run(); });
  }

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
