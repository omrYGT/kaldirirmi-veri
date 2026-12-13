/* Kaldırır Mı? — kaydırınca toplanan bilgisayar.
   Kullanım: <section id="kur" data-fps="67" data-metin='{"bekle":..,"hesap":..,"sonuc":..,"renk":"#4ADE80","adim":[6 metin]}'>
   İçindeki data-k öğeleri için referans.html'e bak. Sayfa kaydırılabiliyorsa bölüm 2.6 ekran boyu uzar ve
   içerik ekrana sabitlenip (sticky) kaydırmayla ilerler; kaydırma yoksa (ör. tasarım önizlemesi) 10 sn'lik döngüyle oynar.
   prefers-reduced-motion açıksa kurulmuş hâli gösterir. Bağımlılık yok. */
(function(){
  function kurPC(kok){
    var s = this, $ = function(k){ return kok.querySelector('[data-k="' + k + '"]'); };
    var ic = $('ic'), sonucEl = $('sonuc'), bar = $('bar'), hukum = $('hukum'), led = $('led'), isik = $('isik'), alt = $('altyazi');
    var az = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    var PARCA = [
      ['p-kasa', 0.00, 0.10, 0, 30, 0], ['p-anakart', 0.04, 0.16, 0, 40, 0], ['p-ssd', 0.10, 0.20, -60, 0, 0],
      ['p-cpu', 0.14, 0.30, 0, -300, 0], ['p-ram0', 0.30, 0.42, 0, -320, 0], ['p-ram1', 0.36, 0.48, 0, -320, 0],
      ['p-gpu', 0.48, 0.66, 460, -40, 6], ['p-psu', 0.64, 0.76, -40, 240, 0], ['p-kablo', 0.74, 0.84, 0, 0, 0]
    ].map(function(p){ return { el: $(p[0]), a: p[1], b: p[2], dx: p[3], dy: p[4], r: p[5] }; });
    var FAN = ['fan-cpu','fan-g1','fan-g2','fan-o1','fan-o2','fan-o3'].map(function(k){ var el = $(k); return { el: el, cx: +el.getAttribute('data-cx'), cy: +el.getAttribute('data-cy'), a: Math.random() * 360 }; });
    var ADIM = [0,1,2,3].map(function(i){ return $('adim' + i); }), SINIR = [0.14, 0.30, 0.48, 0.64, 0.82];
    var HEDEF = +(kok.getAttribute('data-fps') || 0), T = JSON.parse(kok.getAttribute('data-metin') || '{}'), hedefP = 0, p = 0, raf = 0, hiz = 0, mod = 'zaman', t0 = performance.now(), dis = kok, olcuRaf = 0;
    function ease(e){ var c1 = 1.4, c3 = c1 + 1; return 1 + c3 * Math.pow(e - 1, 3) + c1 * Math.pow(e - 1, 2); }
    function uygula(){
      PARCA.forEach(function(q){
        var e = Math.max(0, Math.min(1, (p - q.a) / (q.b - q.a))), k = ease(e), m = 1 - k;
        q.el.setAttribute('transform', 'translate(' + (q.dx * m).toFixed(1) + ' ' + (q.dy * m).toFixed(1) + ') rotate(' + (q.r * m).toFixed(2) + ' 280 260)');
        q.el.style.opacity = Math.min(1, e * 2.2).toFixed(3);
      });
      var g = Math.max(0, Math.min(1, (p - 0.82) / 0.06));
      led.setAttribute('fill', g > 0.5 ? '#4ADE80' : '#26262A'); isik.style.opacity = (g * 0.9).toFixed(2);
      var cnt = Math.max(0, Math.min(1, (p - 0.84) / 0.14)), f = Math.round(HEDEF * (1 - Math.pow(1 - cnt, 3)));
      if (p < 0.84){ sonucEl.textContent = '—'; sonucEl.style.color = '#3F3F46'; hukum.textContent = T.bekle; hukum.style.color = '#71717A'; }
      else { sonucEl.textContent = f; sonucEl.style.color = cnt >= 1 ? T.renk : '#FFFFFF'; hukum.textContent = cnt >= 1 ? T.sonuc : T.hesap; hukum.style.color = cnt >= 1 ? T.renk : '#A1A1AA'; }
      bar.style.background = T.renk; bar.style.width = (Math.min(1, f / 144) * 100 * (p < 0.84 ? 0 : 1)).toFixed(1) + '%';
      var aktif = -1; for (var i = 0; i < 4; i++){ if (p >= SINIR[i]) aktif = i; }
      ADIM.forEach(function(el, i){
        var bitti = p >= SINIR[i + 1] - 0.02, simdi = i === aktif && !bitti;
        el.style.color = bitti || simdi ? '#FFFFFF' : '#52525B';
        el.querySelector('.isaret-n').style.background = bitti ? '#4ADE80' : 'transparent';
        el.querySelector('.isaret-n').style.borderColor = bitti ? '#4ADE80' : simdi ? '#FFFFFF' : '#2A2A2E';
        el.querySelector('.isaret-n').style.color = bitti ? '#0A0A0A' : simdi ? '#FFFFFF' : '#52525B';
      });
      alt.textContent = p < 0.14 ? T.adim[0] : p < 0.30 ? T.adim[1] : p < 0.48 ? T.adim[2] : p < 0.64 ? T.adim[3] : p < 0.82 ? T.adim[4] : T.adim[5];
    }
    function olc(){
      var ih = window.innerHeight, kaydir = document.documentElement.scrollHeight > ih + 40 && ih < 1500;
      if (az){ mod = 'sabit'; kok.style.height = ''; ic.style.position = ''; ic.style.height = ''; return; }
      if (kaydir){ mod = 'kaydir'; kok.style.height = Math.round(ih * 2.6) + 'px'; ic.style.position = 'sticky'; ic.style.top = '0px'; ic.style.height = ih + 'px'; }
      else { mod = 'zaman'; kok.style.height = ''; ic.style.position = ''; ic.style.height = ''; }
    }
    function hedefAl(now){
      if (mod === 'sabit') return 1;
      if (mod === 'kaydir'){ var r = kok.getBoundingClientRect(), bos = r.height - window.innerHeight; return bos > 0 ? Math.max(0, Math.min(1, -r.top / bos)) : 1; }
      var d = ((now - t0) / 1000) % 10; return d < 6.5 ? d / 6.5 : d < 9.4 ? 1 : 1 - (d - 9.4) / 0.6;
    }
    var dongu = function(now){
      raf = requestAnimationFrame(dongu);
      hedefP = hedefAl(now);
      var once = p; p += (hedefP - p) * (mod === 'kaydir' ? 0.14 : 0.5); if (Math.abs(hedefP - p) < 0.0005) p = hedefP;
      var acik = p >= 0.86 && !az; hiz += ((acik ? 14 : 0) - hiz) * 0.04;
      if (hiz > 0.05) FAN.forEach(function(f, i){ f.a = (f.a + hiz * (i % 2 ? -1 : 1) * (i < 3 ? 1 : 0.8)) % 360; f.el.setAttribute('transform', 'rotate(' + f.a.toFixed(1) + ' ' + f.cx + ' ' + f.cy + ')'); });
      if (once !== p || p === 0) uygula();
    };
    var boyut = function(){ olc(); };
    olc(); uygula(); raf = requestAnimationFrame(dongu);
    window.addEventListener('resize', boyut);
    return function(){ cancelAnimationFrame(raf); window.removeEventListener('resize', boyut); };
  }
  function basla(){ var k = document.getElementById('kur'); if (k && !k.__kur){ k.__kur = true; kurPC(k); } }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', basla); else basla();
})();
