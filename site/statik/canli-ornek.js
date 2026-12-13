/* Kaldırır Mı? — ana sayfadaki "Canlı örnek" kartı.
   Veri: <script type="application/json" id="canli-veri">{"kartlar":[{"ad":..,"cpu":..}],
   "oyunlar":[{"ad":..,"fps":[[düşük,orta,yüksek,ultra] x kart sayısı]}],
   "metin":{"ile":"{kart} ile {oyun}: {hukum}","ultra":..,"yuksek":..,"orta":..,"dusuk":..,"kaldirmaz":..},"bas":{"oyun":1,"kart":1}}</script>
   Markup: #canli içinde [data-oyun=i] sekmeler, [data-kart=i] kart düğmeleri, 4 adet [data-satir] (içinde .dolgu ve .sayi),
   [data-hukum], [data-hukum-nokta], [data-cpu]. FPS ölçeği 240, 60 FPS çizgisi %25'te. */
(function(){
  function renk(f){ return f >= 55 ? '#4ADE80' : f >= 30 ? '#FBBF24' : '#F87171'; }
  function basla(){
    var kok = document.getElementById('canli'), vEl = document.getElementById('canli-veri');
    if (!kok || !vEl || kok.__canli) return; kok.__canli = true;
    var V = JSON.parse(vEl.textContent), M = V.metin, g = (V.bas && V.bas.oyun) || 0, k = (V.bas && V.bas.kart) || 0;
    var sek = kok.querySelectorAll('[data-oyun]'), kar = kok.querySelectorAll('[data-kart]'), sat = kok.querySelectorAll('[data-satir]');
    var hEl = kok.querySelector('[data-hukum]'), hN = kok.querySelector('[data-hukum-nokta]'), cEl = kok.querySelector('[data-cpu]') || document.querySelector('[data-cpu]');
    var goster = [0,0,0,0], raf = 0, az = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    function ciz(){
      var h = V.oyunlar[g].fps[k];
      sek.forEach(function(b, i){ var a = i === g; b.style.color = a ? '#FFFFFF' : '#71717A'; b.style.borderBottomColor = a ? '#FFFFFF' : 'transparent'; b.setAttribute('aria-selected', a); });
      kar.forEach(function(b, i){ var a = i === k; b.style.background = a ? '#FFFFFF' : 'transparent'; b.style.color = a ? '#0A0A0A' : '#A1A1AA'; b.style.borderColor = a ? '#FFFFFF' : '#2A2A2E'; b.setAttribute('aria-pressed', a); });
      sat.forEach(function(r, i){ var d = r.querySelector('.dolgu'); d.style.width = Math.min(100, h[i] / 240 * 100).toFixed(1) + '%'; d.style.backgroundColor = renk(h[i]); });
      var hk = h[3] >= 55 ? M.ultra : h[2] >= 55 ? M.yuksek : h[1] >= 50 ? M.orta : h[0] >= 28 ? M.dusuk : M.kaldirmaz;
      hEl.textContent = M.ile.replace('{kart}', V.kartlar[k].ad).replace('{oyun}', V.oyunlar[g].ad).replace('{hukum}', hk);
      hN.style.background = (h[3] >= 55 || h[2] >= 55) ? '#4ADE80' : h[0] >= 28 ? '#FBBF24' : '#F87171';
      if (cEl) cEl.textContent = V.kartlar[k].cpu;
      var bas = goster.slice(), t0 = performance.now(); cancelAnimationFrame(raf);
      var adim = function(t){
        var e = az ? 1 : Math.min(1, (t - t0) / 650), q = 1 - Math.pow(1 - e, 3);
        goster = bas.map(function(b, i){ return Math.round(b + (h[i] - b) * q); });
        sat.forEach(function(r, i){ r.querySelector('.sayi').textContent = goster[i]; });
        if (e < 1) raf = requestAnimationFrame(adim);
      };
      raf = requestAnimationFrame(adim);
    }
    sek.forEach(function(b){ b.addEventListener('click', function(){ g = +b.getAttribute('data-oyun'); ciz(); }); });
    kar.forEach(function(b){ b.addEventListener('click', function(){ k = +b.getAttribute('data-kart'); ciz(); }); });
    ciz();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', basla); else basla();
})();
