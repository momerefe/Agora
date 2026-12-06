/* Bildirimler (ör. "Çıkış yaptınız"): × ile hemen, değilse birkaç saniye sonra kapanır.
   Sayfanın geri kalanından bağımsız çalışsın diye en başta ve ayrı bir blokta. */
(function () {
  function close(p) {
    if (!p || p.classList.contains('out')) return;
    p.classList.add('out');
    setTimeout(function () { p.remove(); }, 300);
  }
  document.addEventListener('click', function (e) {
    var x = e.target.closest && e.target.closest('.flash-x');
    if (x) close(x.closest('p'));
  });
  document.querySelectorAll('.flash p').forEach(function (p, i) {
    setTimeout(function () { close(p); }, 4500 + i * 500);
  });
})();

/* Açılış sayfası: kaydırmalı 3D hikâye ve giriş/kayıt kartı. Kaynak: prototip/giris.html */

/* ================= KAYDIRMALI 3D HİKÂYE ================= */
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const seg = (p, a, b) => clamp((p - a) / (b - a));
const smooth = (a, b, v) => { const t = seg(v, a, b); return t * t * (3 - 2 * t); };
const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const mix = (a, b, t) => a + (b - a) * t;
const keys = (p, arr) => { for (let i = 1; i < arr.length; i++) if (p <= arr[i][0]) return mix(arr[i-1][1], arr[i][1], ease(seg(p, arr[i-1][0], arr[i][0]))); return arr[arr.length-1][1]; };
const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;

const story = $('#story'), scene = $('#scene'), phone = $('#phone'), shadow = $('#shadow');
const FRONT = $('.ph-front'), BACK = $('.ph-back'), CAM = $('#cam');

/* Telefon gövdesi: kalınlık boyunca üst üste ince katmanlar (ön ve arka yüz arasında).
   Uçlara yaklaşan katmanlar biraz içeri çekilir ve koyulaşır; kenar yuvarlak görünür. */
(function buildPhoneBody(){
  const N = 22, HALF = 12, EDGE = 5, R = 44, W = 260;
  const frag = document.createDocumentFragment();
  for (let i = 0; i < N; i++){
    const z = -HALF + (2 * HALF) * i / (N - 1);
    const d = Math.abs(z) - (HALF - EDGE);
    const inset = d > 0 ? EDGE - Math.sqrt(Math.max(0, EDGE * EDGE - d * d)) : 0;
    const light = 28 + 40 * Math.pow(Math.cos((z / HALF) * Math.PI / 2), 2);
    const s = document.createElement('div');
    s.className = 'ph-slice';
    s.style.cssText = `inset:${inset.toFixed(2)}px;border-radius:${(R - inset).toFixed(2)}px;transform:translateZ(${z.toFixed(2)}px);background:hsl(229,18%,${light.toFixed(1)}%)`;
    frag.appendChild(s);
  }
  // kamera modülünün kabarıklığı (arka yüzün dışında 3 katman)
  for (let k = 1; k <= 3; k++){
    const s = document.createElement('div');
    s.className = 'ph-slice';
    s.style.cssText = `left:132px;top:16px;width:112px;height:112px;border-radius:32px;transform:translateZ(${-13 - k}px);background:hsl(230,38%,${20 + k * 4}%)`;
    frag.appendChild(s);
  }
  // yan düğmeler: sağda güç, solda eylem ve iki ses düğmesi
  [['r', 150, 82], ['l', 112, 30], ['l', 166, 56], ['l', 234, 56]].forEach(([side, top, h]) => {
    const b = document.createElement('div');
    b.className = 'ph-btn';
    const cx = side === 'r' ? W + 1.5 : -1.5;
    b.style.cssText = `left:${cx - 5}px;top:${top}px;height:${h}px;transform:rotateY(90deg)`;
    frag.appendChild(b);
  });
  phone.prepend(frag);
})();
const chaps = $$('.chap'), screens = $$('.scr'), cards = $$('.fc'), pills = $$('.sp'), dots = $$('#dots button');
const N = chaps.length;
let target = 0, cur = 0, mx = 0, my = 0, cmx = 0, cmy = 0, SC = 1, mobile = false;
const t0 = performance.now();
const STAGE_TEXT = document.getElementById('story').dataset;
const TYPED = STAGE_TEXT.typed;
const CARD_Y = [-190, -60, 110, 220, -130, 40];

function measure(){
  mobile = innerWidth <= 820;
  SC = mobile ? Math.min(.62, innerHeight / 1150) : clamp(innerHeight / 900, .7, 1.1);
}
function readScroll(){
  const r = story.getBoundingClientRect();
  target = clamp(-r.top / (story.offsetHeight - innerHeight));
  $('#top').classList.toggle('solid', scrollY > story.offsetHeight - innerHeight * 1.2);
}
const T = (x, y, z, extra = '') => `translate3d(${x}px,${y}px,${z}px) ${extra} translate(-50%,-50%)`;

function render(p, time){
  const idle = RM ? 0 : time;
  /* metin bölümleri */
  chaps.forEach((el, k) => {
    const L = p * N - k;
    const o = (k === 0 ? 1 : smooth(0, .16, L)) * (k === N - 1 ? 1 : 1 - smooth(.84, 1, L));
    el.style.opacity = o;
    el.style.visibility = o < .01 ? 'hidden' : 'visible';
    el.style.translate = `0 ${(.5 - clamp(L, 0, 1)) * (k === 0 ? 0 : 50) - (k === 0 ? smooth(.5, 1, L) * 60 : 0)}px`;
  });
  const ci = Math.min(N - 1, Math.floor(p * N + 1e-4));
  dots.forEach((d, i) => d.classList.toggle('on', i === ci));
  $('#hint').style.opacity = 1 - smooth(0, .03, p);

  /* sahne: imleçle hafif eğilme */
  scene.style.transform = `translate(-50%,-50%) scale(${SC}) rotateX(${-cmy * 5}deg) rotateY(${cmx * 7}deg)`;

  /* telefon */
  const bob = Math.sin(idle / 900) * 8;
  const ry = keys(p, [[0,-28],[.2,-20],[.4,-6],[.55,0],[.72,8],[.82,8],[1,360]]);
  const rx = keys(p, [[0,10],[.45,3],[1,3]]);
  const pz = keys(p, [[0,0],[.6,0],[.7,-70],[.8,-70],[1,30]]);
  const intro = RM ? 1 : ease(clamp((time - t0) / 1300));
  phone.style.transform = T(0, bob + (1 - intro) * 80, pz, `rotateX(${rx}deg) rotateY(${ry + (1 - intro) * -40}deg)`);
  phone.style.opacity = intro < 1 ? intro : '';
  const facing = Math.cos((ry + (1 - intro) * -40 + cmx * 7) * Math.PI / 180) >= 0;
  FRONT.style.visibility = facing ? 'visible' : 'hidden';
  BACK.style.visibility = facing ? 'hidden' : 'visible';
  CAM.style.visibility = facing ? 'hidden' : 'visible';
  shadow.style.transform = T(0, 330, -40, `rotateX(90deg) scale(${1 - bob / 80})`);
  $('#glare').style.backgroundPosition = `${50 + ((ry % 360) - 0) * 1.6}% 0`;

  /* telefon ekranları */
  screens.forEach((s, k) => {
    const c = (k + .5) / N, d = Math.abs(p - c) * N;
    let o = 1 - smooth(.42, .58, d);
    if (k === 0 && p < c) o = 1;
    if (k === N - 1 && p > c) o = 1;
    s.style.opacity = o;
  });
  // 1: yazma animasyonu
  const tt = seg(p, .23, .32);
  $('#tile0').classList.toggle('on', p > .215);
  $('#typed').textContent = TYPED.slice(0, Math.round(tt * TYPED.length));
  $('#bar1').style.width = seg(p, .32, .345) * 92 + '%';
  $('#bar2').style.width = seg(p, .345, .365) * 64 + '%';
  $('#tog').classList.toggle('on', p > .368);
  const sent = p > .385;
  $('#send').classList.toggle('done', sent);
  $('#send').textContent = sent ? STAGE_TEXT.sent : STAGE_TEXT.send;
  // 2: durum ilerlemesi
  const sp = seg(p, .43, .57);
  $('#fill').style.width = `calc((100% - 12px) * ${sp})`;
  for (let i = 0; i < 4; i++){
    const on = sp >= i / 3 - .001 && p > .425;
    $('#st' + i).classList.toggle('on', on);
    $('#msg' + i).classList.toggle('on', on);
  }
  // 3: onay
  const ck = ease(seg(p, .6, .66));
  $('#check').style.transform = `scale(${.4 + ck * .6}) rotate(${(1 - ck) * -30}deg)`;

  /* yüzen kartlar */
  const R = mobile ? 330 : 345;
  cards.forEach((el, i) => {
    const ang = i / cards.length * Math.PI * 2 + p * 2.6 + idle / 9000;
    const ox = Math.cos(ang) * R + (mobile ? 0 : 50), oz = Math.sin(ang) * R * (mobile ? .45 : .9);
    const oy = CARD_Y[i] + Math.sin(idle / 1100 + i) * 10;
    const pop = RM ? 1 : ease(clamp((time - t0 - 250 - i * 110) / 900));
    const k1 = ease(seg(p, .2 + i * .018, .3 + i * .018));   // telefona girer
    const k4 = ease(seg(p, .84 + i * .012, .96 + i * .006)); // finalde geri gelir
    let x, y, z, s, o;
    if (p < .7){ x = mix(ox, 0, k1); y = mix(oy, -60, k1); z = mix(oz, 40, k1); s = mix(1, .18, k1) * pop; o = (1 - smooth(.7, 1, k1)) * pop; }
    else { const rr = R * 1.12; x = mix(0, Math.cos(ang) * rr, k4); y = mix(-60, CARD_Y[i] * 1.1, k4); z = mix(0, Math.sin(ang) * rr * (mobile ? .45 : .9), k4); s = mix(.2, .92, k4); o = k4; }
    el.style.transform = T(x, y, z, `rotateY(${-cmx * 7 + Math.sin(ang) * -18}deg) scale(${s})`);
    el.style.opacity = o;
    el.style.visibility = o < .01 ? 'hidden' : 'visible';
  });

  /* durum adımları */
  pills.forEach((el, i) => {
    const x = mobile ? (i % 2 ? 95 : -95) : 265 + i * 14;
    const y = mobile ? -215 + i * 125 : -185 + i * 118;
    const z = mobile ? 190 : 70 + i * 22;
    const inn = ease(seg(p, .4 + i * .025, .45 + i * .025));
    const out = smooth(.6, .65, p);
    el.style.transform = T(x, y + (1 - inn) * 40, z - (1 - inn) * 120 + out * 200, `scale(${mobile ? .9 : 1})`);
    el.style.opacity = inn * (1 - out);
    el.style.visibility = inn * (1 - out) < .01 ? 'hidden' : 'visible';
    el.classList.toggle('lit', sp >= i / 3 - .001 && p > .425);
  });

  /* sonuç kartları */
  const kc = ease(seg(p, .6, .7)), ka = ease(seg(p, .63, .73)), ko = 1 - smooth(.8, .85, p);
  const oc = $('#ocal'), oa = $('#oann');
  oc.style.transform = T(mix(0, mobile ? 120 : 260, kc), mix(0, mobile ? -230 : -150, kc), mix(-60, 150, kc), `rotateY(${-14 * kc}deg) scale(${mix(.3, 1, kc)})`);
  oc.style.opacity = kc * ko;
  oa.style.transform = T(mix(0, mobile ? -110 : -230, ka), mix(0, mobile ? 230 : 170, ka), mix(-60, 110, ka), `rotateY(${14 * ka}deg) scale(${mix(.3, 1, ka)})`);
  oa.style.opacity = ka * ko;

  /* arka plan */
  $('#floor').style.backgroundPosition = `0 ${p * 1400}px`;
  $('#stars').style.transform = `translateY(${-p * 120}px)`;
  $('#orbA').style.transform = `translate(${-p * 220}px,${p * 140}px) scale(${1 + p * .4})`;
  $('#orbB').style.transform = `translate(${-p * 300}px,${-p * 260}px)`;
}

function frame(time){
  const k = RM ? 1 : .11;
  cur += (target - cur) * k;
  if (Math.abs(target - cur) < 1e-4) cur = target;
  cmx += (mx - cmx) * .06; cmy += (my - cmy) * .06;
  render(cur, time);
  requestAnimationFrame(frame);
}
addEventListener('scroll', readScroll, {passive:true});
addEventListener('resize', () => { measure(); readScroll(); });
if (!RM) addEventListener('pointermove', e => { mx = e.clientX / innerWidth * 2 - 1; my = e.clientY / innerHeight * 2 - 1; }, {passive:true});
dots.forEach(d => d.addEventListener('click', () => {
  const ch = +d.dataset.ch;
  scrollTo({top: story.offsetTop + ((ch + .5) / N) * (story.offsetHeight - innerHeight), behavior: RM ? 'auto' : 'smooth'});
}));
measure(); readScroll(); requestAnimationFrame(frame);

/* sözler ve form kartı: görünür olunca içeri gir */
const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting){ e.target.classList.add('in'); io.unobserve(e.target); } }), {threshold:.2});
$$('.why-card').forEach((c, i) => { c.style.transitionDelay = `${i * 90}ms`; io.observe(c); });
io.observe($('#auth-card'));
if (!RM) $$('.why-card').forEach(c => {
  c.addEventListener('pointermove', e => { const r = c.getBoundingClientRect(); const x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5; c.style.transitionDelay = '0ms'; c.style.transform = `perspective(700px) rotateY(${x * 12}deg) rotateX(${-y * 12}deg)`; });
  c.addEventListener('pointerleave', () => { c.style.transform = ''; });
});


/* ================= GİRİŞ / KAYIT KARTI ================= */
function setTab(which){
  const tl = $('#tab-login'), tr = $('#tab-register');
  if (!tl) return;
  const login = which === 'login';
  tl.setAttribute('aria-selected', String(login));
  tr.setAttribute('aria-selected', String(!login));
  $('#f-login').hidden = !login;
  $('#f-register').hidden = login;
}
$('#tab-login')?.addEventListener('click', () => setTab('login'));
$('#tab-register')?.addEventListener('click', () => setTab('register'));
$$('[data-go]').forEach(b => b.addEventListener('click', () => {
  setTab(b.dataset.go);
  $('#giris').scrollIntoView({behavior: RM ? 'auto' : 'smooth'});
  const first = b.dataset.go === 'login' ? $('#id_login') : $('#id_full_name');
  if (first) setTimeout(() => first.focus({preventScroll:true}), RM ? 0 : 900);
}));
$$('[data-show]').forEach(b => b.addEventListener('click', () => {
  const i = document.getElementById(b.dataset.show);
  i.type = i.type === 'password' ? 'text' : 'password';
  b.textContent = i.type === 'password' ? b.dataset.labelShow : b.dataset.labelHide;
}));
/* Sunucu formu hatayla geri döndürdüyse ya da giriş gerekiyorsa doğrudan forma in */
const card = $('#auth-card');
if (card && card.dataset.focus){
  card.classList.add('in');
  document.documentElement.style.scrollBehavior = 'auto';
  $('#giris').scrollIntoView();
  document.documentElement.style.scrollBehavior = '';
  card.querySelector('[aria-invalid="true"]')?.focus({preventScroll:true});
}

