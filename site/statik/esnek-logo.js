/* Kaldırır Mı? — esnek logo noktası.
   Kullanım: logo SVG'sine class="logo-esnek" ver; içinde data-k="harf" (K çizgileri <g>), data-k="ip" (path),
   data-k="halka" (circle), data-k="nokta" (ellipse) ve data-k="tut" (görünmez büyük circle, r=110) olsun.
   data-selam="1" olan logo sayfa açılınca bir kez hafifçe zıplar. Bağımlılık yok. */
(function(){
  function esnekLogo(svg){
    var s = this, $ = function(k){ return svg.querySelector('[data-k="' + k + '"]'); };
    var nokta = $('nokta'), ip = $('ip'), harf = $('harf'), halka = $('halka'), tut = $('tut');
    var AX = 614.9, AY = 491.1, R0 = 22, LPX = 120;
    var az = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    var x = 0, y = 0, vx = 0, vy = 0, suruk = false, raf = 0, ox = 0, oy = 0, tilt = 0, tv = 0;
    var dalga = 0, dalgaT = 0, halkaT = -1, surukledi = false, bx = 0, by = 0, son = 0;
    function birim(){ var m = svg.getScreenCTM(); return m ? Math.abs(m.a) : 0.12; }
    function svgNokta(e){ var m = svg.getScreenCTM(); if (!m) return { x: AX, y: AY }; var p = new DOMPoint(e.clientX, e.clientY).matrixTransform(m.inverse()); return { x: p.x, y: p.y }; }
    function ciz(t){
      var d = Math.hypot(x, y), hz = Math.hypot(vx, vy), u = birim();
      var ger = Math.min(0.55, hz * u / 60), a = Math.atan2(vy, vx) * 180 / Math.PI;
      if (suruk){ ger = Math.min(0.35, d * u / 400); a = Math.atan2(y, x) * 180 / Math.PI; }
      nokta.setAttribute('cx', (AX + x).toFixed(1)); nokta.setAttribute('cy', (AY + y).toFixed(1));
      nokta.setAttribute('rx', (R0 * (1 + ger)).toFixed(1)); nokta.setAttribute('ry', (R0 / (1 + ger)).toFixed(1));
      nokta.setAttribute('transform', 'rotate(' + a.toFixed(1) + ' ' + (AX + x).toFixed(1) + ' ' + (AY + y).toFixed(1) + ')');
      if (tut){ tut.setAttribute('cx', (AX + x).toFixed(1)); tut.setAttribute('cy', (AY + y).toFixed(1)); }
      if (d < 3 && dalga < 0.5){ ip.setAttribute('d', ''); }
      else {
        var n = 18, px = -y / (d || 1), py = x / (d || 1), yol = 'M' + AX + ' ' + AY;
        var gen = suruk ? 0 : dalga * Math.exp(-(t - dalgaT) * 4) * Math.sin((t - dalgaT) * 38);
        for (var i = 1; i <= n; i++){ var k = i / n, sp = gen * (Math.sin(Math.PI * k) + 0.35 * Math.sin(Math.PI * k * 2)); yol += ' L' + (AX + x * k + px * sp).toFixed(1) + ' ' + (AY + y * k + py * sp).toFixed(1); }
        ip.setAttribute('d', yol); ip.setAttribute('stroke-width', (Math.max(2, 4.5 - d * u / 50) / u).toFixed(1));
      }
      harf.setAttribute('transform', 'rotate(' + tilt.toFixed(2) + ' 470 653)');
      if (halkaT >= 0){ var e = (t - halkaT) / 0.6; if (e >= 1){ halkaT = -1; halka.setAttribute('opacity', 0); } else { halka.setAttribute('r', (R0 + 70 * e).toFixed(1)); halka.setAttribute('opacity', (0.7 * (1 - e)).toFixed(2)); halka.setAttribute('stroke-width', (8 * (1 - e) + 1).toFixed(1)); } }
    }
    function adim(now){
      var t = now / 1000, dt = Math.min(0.033, son ? t - son : 0.016); son = t;
      if (!suruk){
        var k = az ? 260 : 170, c = az ? 32 : 9;
        var ax = -k * x - c * vx, ay = -k * y - c * vy; vx += ax * dt; vy += ay * dt;
        var oncex = x; x += vx * dt; y += vy * dt;
        if (halkaT < 0 && surukledi && Math.hypot(x, y) < 20 && Math.hypot(vx, vy) > 400){ halkaT = t; surukledi = false; }
      }
      var ht = Math.max(-9, Math.min(9, x / 45)); tv += ((ht - tilt) * 120 - tv * 10) * dt; tilt += tv * dt;
      ciz(t);
      var dur = !suruk && Math.hypot(x, y) < 0.3 && Math.hypot(vx, vy) < 2 && Math.abs(tilt) < 0.05 && halkaT < 0 && (t - dalgaT > 1);
      if (dur){ x = y = vx = vy = 0; tilt = tv = 0; ciz(t); raf = 0; son = 0; return; }
      raf = requestAnimationFrame(adim);
    }
    function basla(){ if (!raf){ son = 0; raf = requestAnimationFrame(adim); } }
    var bas = function(e){
      suruk = true; surukledi = false; var p = svgNokta(e); ox = p.x - (AX + x); oy = p.y - (AY + y); bx = e.clientX; by = e.clientY;
      try { tut.setPointerCapture(e.pointerId); } catch (z) {}
      e.preventDefault(); e.stopPropagation(); basla();
    };
    var gez = function(e){
      if (!suruk) return;
      var p = svgNokta(e), hx = p.x - ox - AX, hy = p.y - oy - AY, d = Math.hypot(hx, hy), L = LPX / birim();
      if (Math.hypot(e.clientX - bx, e.clientY - by) > 4) surukledi = true;
      var yeni = d > 0 ? L * Math.tanh(d / L) / d : 0, nx = hx * yeni, ny = hy * yeni, n = performance.now() / 1000, dt = Math.max(0.008, n - (gez.t || n - 0.016));
      vx = (nx - x) / dt; vy = (ny - y) / dt; x = nx; y = ny; gez.t = n;
    };
    var birak = function(){
      if (!suruk) return; suruk = false;
      var u = birim(); dalga = Math.min(12 / u, Math.hypot(x, y) * 0.22); dalgaT = performance.now() / 1000;
      vx *= 0.4; vy *= 0.4; if (Math.hypot(x, y) * u > 12) surukledi = true; basla();
    };
    var tikla = function(e){ if (surukledi || Math.hypot(x, y) > 2){ e.preventDefault(); e.stopPropagation(); } };
    tut.addEventListener('pointerdown', bas); tut.addEventListener('pointermove', gez);
    tut.addEventListener('pointerup', birak); tut.addEventListener('pointercancel', birak); tut.addEventListener('lostpointercapture', birak);
    var link = svg.closest('a'); if (link) link.addEventListener('click', tikla, true);
    var selam = 0;
    if (!az && svg.getAttribute('data-selam') === '1'){ selam = setTimeout(function(){ vx = 900; vy = -700; surukledi = true; basla(); }, 1600); }
    return function(){ clearTimeout(selam); cancelAnimationFrame(raf); tut.removeEventListener('pointerdown', bas); tut.removeEventListener('pointermove', gez); tut.removeEventListener('pointerup', birak); tut.removeEventListener('pointercancel', birak); tut.removeEventListener('lostpointercapture', birak); if (link) link.removeEventListener('click', tikla, true); };
  }
  function basla(){ document.querySelectorAll('svg.logo-esnek').forEach(function(svg){ if (!svg.__esnek){ svg.__esnek = true; esnekLogo(svg); } }); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', basla); else basla();
})();
