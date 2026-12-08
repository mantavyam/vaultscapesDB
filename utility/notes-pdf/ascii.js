(function () {
  // Static ASCII breathing field (print version of the Swiss template's IKB cover field)
  var RAMP = ' .·:-=+*#%@';
  function draw(c) {
    var r = c.getBoundingClientRect(), dpr = 3;
    c.width = Math.round(r.width * dpr); c.height = Math.round(r.height * dpr);
    var g = c.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, r.width, r.height);
    var cw = 9, ch = 13;
    g.font = '500 10px "JetBrains Mono", monospace'; g.textBaseline = 'top';
    var cols = Math.ceil(r.width / cw), rows = Math.ceil(r.height / ch);
    for (var y = 0; y < rows; y++) for (var x = 0; x < cols; x++) {
      var u = x / cols, v = y / rows;
      var n = Math.sin(u * 7.1 + Math.cos(v * 3.3) * 1.7) * Math.cos(v * 5.2 - u * 2.4) +
              0.55 * Math.sin((u + v) * 11.0 + 1.3);
      // denser toward lower right, fading toward the title area (upper left)
      var w = Math.min(1, Math.max(0, (u * 0.9 + v * 0.45) - 0.62) * 1.9);
      // keep the stats row (bottom ~22%) and the header band clear
      if (v > 0.70) w *= Math.max(0, 1 - (v - 0.70) / 0.06);
      if (v < 0.10) w *= Math.max(0, v / 0.10);
      var d = (n * 0.5 + 0.5) * w;
      if (d < 0.08) continue;
      var k = Math.min(RAMP.length - 1, Math.floor(d * RAMP.length));
      g.fillStyle = 'rgba(255,255,255,' + (0.18 + d * 0.5).toFixed(3) + ')';
      g.fillText(RAMP[k], x * cw, y * ch);
    }
  }
  function all() { document.querySelectorAll('canvas.ascii-bg').forEach(draw); }
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(all); else window.addEventListener('load', all);
  window.addEventListener('beforeprint', all);
})();
