// Günün Konuları — mobil uygulama (Android / iOS)
// kuranvemeali.com "GÜNÜN KONULARI" bölümünü telefondan doğrudan okur.
import { Capacitor, CapacitorHttp } from "@capacitor/core";
import { App } from "@capacitor/app";
import { Browser } from "@capacitor/browser";

const SITE = "https://www.kuranvemeali.com";
const HOSTS = ["www.kuranvemeali.com", "kuranvemeali.com"];
const KONTROL_DK = 30;               // uygulama açıkken kaç dakikada bir siteye bakılsın
const UA = "Mozilla/5.0 (Linux; Android 14; Mobile) GununKonulari/1.0";
const NATIVE = Capacitor.isNativePlatform();
// Web sürümü (iPhone/Android "Ana Ekrana Ekle"): veriyi GitHub'ın birkaç saatte bir hazırladığı JSON'dan okur.
const WEB = typeof WEB_SURUMU !== "undefined" && WEB_SURUMU;

async function webVerisi() {
  const r = await fetch("veri/bugun.json?t=" + Date.now(), { cache: "no-store" });
  if (!r.ok) throw new Error("Veri alınamadı (" + r.status + ")");
  const d = await r.json();
  // Ayet, tefsir ve soru ayrıntılarını telefona kaydet (çevrimdışı ve geçmiş günler için)
  const c = oku();
  for (const tur of ["topics", "tefsir", "sorular"]) {
    c[tur] = Object.assign(c[tur] || {}, (d.detay || {})[tur] || {});
    const k = Object.keys(c[tur]); if (k.length > 400) k.slice(0, k.length - 400).forEach(x => delete c[tur][x]);
  }
  yaz(c);
  return { tarih: d.tarih, konular: d.konular, sorular: d.sorular, guncellendi: d.guncellendi };
}

// ---------------------------------------------------------------- ağ
async function getir(url, derinlik = 0) {
  const u = new URL(url);
  if (!HOSTS.includes(u.hostname)) throw new Error("Yalnızca kuranvemeali.com okunabilir.");
  let body;
  if (NATIVE) {
    const r = await CapacitorHttp.get({ url, headers: { "User-Agent": UA, "Accept-Language": "tr" },
      responseType: "text", connectTimeout: 20000, readTimeout: 20000 });
    if (r.status >= 400) throw new Error("Site yanıt vermedi (" + r.status + ")");
    body = typeof r.data === "string" ? r.data : String(r.data);
  } else {
    const r = await fetch(url);               // tarayıcıda deneme için
    if (!r.ok) throw new Error("Site yanıt vermedi (" + r.status + ")");
    body = await r.text();
  }
  const m = body.match(/^\s*<meta http-equiv="refresh" content="0;URL=([^"]+)"/i);
  if (m && m[1] !== url && derinlik < 3) return getir(m[1], derinlik + 1);
  return body;
}

// ---------------------------------------------------------------- ayrıştırıcılar
const ENT = document.createElement("textarea");
function unescapeHtml(s) { ENT.innerHTML = s; return ENT.value; }
function temizle(s) {
  s = (s || "").replace(/<br\s*\/?>/gi, "\n").replace(/<\/p\s*>/gi, "\n\n").replace(/<[^>]+>/g, "");
  s = unescapeHtml(s).replace(/ /g, " ");
  s = s.replace(/[ \t\r\f\v]+/g, " ").replace(/ *\n */g, "\n").replace(/\n{3,}/g, "\n\n");
  s = s.replace(/([^\n])\n(?!\n)/g, "$1 ").replace(/\n\n\s+/g, "\n\n");
  return s.replace(/ {2,}/g, " ").trim();
}

function anaSayfa(body) {
  const bas = body.indexOf("GÜNÜN KONULARI");
  if (bas < 0) throw new Error("Sitede 'GÜNÜN KONULARI' bölümü bulunamadı (site yapısı değişmiş olabilir).");
  const sorBas = body.indexOf("SORULARLA KUR", bas);
  const blok = body.slice(bas, sorBas > 0 ? sorBas : bas + 8000);
  const konular = [...blok.matchAll(/<h4>\s*<a href="([^"]+)">([\s\S]*?)<\/a>\s*<\/h4>\s*<p>([\s\S]*?)<\/p>/g)]
    .map(m => ({ url: m[1].trim(), baslik: temizle(m[2]), ayet_sayisi: temizle(m[3]) }));
  let sorular = [];
  if (sorBas > 0) {
    const sb = body.slice(sorBas, body.indexOf("</section>", sorBas));
    sorular = [...sb.matchAll(/<a href="(https?:\/\/[^"]+\/soru\/[^"]+)">([\s\S]*?)<\/a>/g)]
      .map(m => ({ url: m[1], soru: temizle(m[2]) }));
  }
  if (!konular.length) throw new Error("Günün konuları okunamadı (site yapısı değişmiş olabilir).");
  return { konular, sorular };
}

function konuSayfasi(body) {
  const t = body.match(/<h4 class="panel-title">\s*([\s\S]*?)\s*<\/h4>/);
  const ayetler = [];
  body.split('<div class="row" style="border-bottom:3px dashed').slice(1).forEach(p => {
    const ref = p.match(/<h4 class="text-center">\s*<a href="([^"]+)">\s*([\s\S]*?)\s*<\/a>/);
    if (!ref) return;
    const ar = p.match(/<div class="arapca[^"]*">([\s\S]*?)<\/div>/);
    const ml = p.match(/<div class="text-info"[^>]*>([\s\S]*?)<\/div>/);
    const tf = p.match(/href="([^"]+-ayeti-tefsiri)"/);
    const su = p.match(/href="([^"]+-suresi)"/);
    ayetler.push({ referans: temizle(ref[2]), meal_url: ref[1], arapca: ar ? temizle(ar[1]) : "",
      meal: ml ? temizle(ml[1]) : "", tefsir_url: tf ? tf[1] : "", sure_url: su ? su[1] : "" });
  });
  return { baslik: t ? temizle(t[1]) : "", ayetler };
}

function tefsirSayfasi(body) {
  const o = { baslik: "", tefsir: "", kaynak: "", hakkinda: "", konusu: "", nuzul: "" };
  const h = body.match(/<h3>([\s\S]*?)<\/h3>/); if (h) o.baslik = temizle(h[1]);
  const t = body.match(/TEFSİR:<\/h4>([\s\S]*?)<div class="alert alert-warning">/);
  if (t) {
    let c = t[1];
    const k = c.match(/<h5>\s*Kaynak:([\s\S]*?)<\/h5>/);
    if (k) { o.kaynak = temizle(k[1]); c = c.slice(0, k.index); }
    o.tefsir = temizle(c);
  }
  [["hakkinda", "Hakkında"], ["konusu", "Konusu"], ["nuzul", "Nuzül Sebebi"]].forEach(([k, l]) => {
    const m = body.match(new RegExp("<h4>[^<]*Sûresi " + l + "</h4>([\\s\\S]*?)</div>"));
    if (m) o[k] = temizle(m[1]);
  });
  return o;
}

function soruSayfasi(body) {
  const m = body.match(/<section id="about">([\s\S]*?)<\/section>/);
  let c = m ? temizle(m[1].replace(/<(script|style|form)[^>]*>[\s\S]*?<\/\1>/g, "")) : "";
  c = c.split("DİĞER SORULAR")[0];
  const k = c.match(/CEVAP:\s*([\s\S]*)/); if (k) c = k[1];
  return { cevap: c.trim().slice(0, 4000) };
}

// ---------------------------------------------------------------- önbellek (telefonda kalıcı)
const KEY = "gunun_konulari_v1";
function oku() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }
function yaz(c) { try { localStorage.setItem(KEY, JSON.stringify(c)); } catch (e) {} }
const bugunStr = () => new Date().toLocaleDateString("sv");   // YYYY-MM-DD (yerel saat)
const saat = () => new Date().toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });

async function bugun() {
  let gun = bugunStr(); const simdi = saat();
  try {
    let data;
    if (WEB) { const w = await webVerisi(); gun = w.tarih || gun; data = { konular: w.konular, sorular: w.sorular }; }
    else data = anaSayfa(await getir(SITE + "/"));
    const c = oku(); c.days = c.days || {};
    const eski = c.days[gun];
    const ayni = eski && eski.konular.map(k => k.url).join() === data.konular.map(k => k.url).join();
    data.alindi = ayni ? eski.alindi : simdi;
    c.days[gun] = data;
    const gunler = Object.keys(c.days).sort();
    while (gunler.length > 120) delete c.days[gunler.shift()];   // ~4 ay geçmiş
    yaz(c);
    return { tarih: gun, kaynak: "canli", kontrol: simdi, ...data };
  } catch (e) {
    const c = oku(), gunler = Object.keys(c.days || {}).sort();
    if (!gunler.length) throw e;
    const son = gunler[gunler.length - 1];
    return { tarih: son, kaynak: "cevrimdisi", hata: e.message, kontrol: simdi, ...c.days[son] };
  }
}

async function onbellekli(tur, url, ayristir) {
  const c = oku(); c[tur] = c[tur] || {};
  if (c[tur][url]) return c[tur][url];
  if (WEB) {
    await webVerisi();
    const w = (oku()[tur] || {})[url];
    if (w) return w;
    throw new Error("Bu içerik kayıtlı değil. İnternete bağlanınca tekrar deneyin.");
  }
  const d = ayristir(await getir(url));
  const c2 = oku(); c2[tur] = c2[tur] || {}; c2[tur][url] = d;
  const k = Object.keys(c2[tur]); if (k.length > 300) k.slice(0, 80).forEach(x => delete c2[tur][x]);
  yaz(c2);
  return d;
}

// ---------------------------------------------------------------- arayüz
const $ = s => document.querySelector(s);
const esc = s => (s || "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
let day = null, aktif = null, gorunum = "liste", gecmisModu = false, sonKontrol = 0;
const imza = d => d ? d.tarih + "|" + d.konular.map(k => k.url).join() : "";

function tarihYaz(d) {
  try { return new Date(d + "T12:00").toLocaleDateString("tr-TR", { weekday: "long", day: "numeric", month: "long" }); }
  catch (e) { return d; }
}
function toast(t) { const e = $("#toast"); e.textContent = t; e.classList.add("on"); setTimeout(() => e.classList.remove("on"), 3500); }
function disariAc(url) { if (NATIVE) Browser.open({ url }); else window.open(url, "_blank"); }

function goster(v) {
  gorunum = v;
  $("#liste").hidden = v !== "liste";
  $("#detay").hidden = v === "liste";
  $("#geri").hidden = v === "liste";
  $("#baslik").textContent = v === "liste" ? "Günün Konuları" : "Konular";
  $("#gecmis").hidden = v !== "liste";
  $("#meta").hidden = v !== "liste";
  window.scrollTo(0, 0);
}

function meta() {
  if (!day) return;
  const k = { canli: "güncel", cevrimdisi: "çevrimdışı · son kayıt", gecmis: "geçmiş kayıt" }[day.kaynak] || "";
  $("#meta").textContent = `${tarihYaz(day.tarih)} · ${k}` + (day.kaynak !== "gecmis" ? ` · kontrol ${day.kontrol}` : "");
}

function listeCiz() {
  meta();
  const gunler = Object.keys(oku().days || {}).sort().reverse();
  $("#gecmis").innerHTML = gunler.map((d, i) => `<option value="${d}" ${d === day.tarih ? "selected" : ""}>${i === 0 ? "Bugün" : d}</option>`).join("");
  let h = "";
  if (day.hata) h += `<div class="err">Siteye ulaşılamadı. İnternet gelince otomatik güncellenecek.</div>`;
  h += '<div class="sec">Günün konuları</div>';
  day.konular.forEach((k, i) => h += `<button class="konu" data-i="${i}"><span class="badge">${esc(k.ayet_sayisi)}</span><b>${esc(k.baslik)}</b><small>ile ilgili ayetler ›</small></button>`);
  if (day.sorular && day.sorular.length) {
    h += `<div class="sec">Sorularla Kur'an-ı Kerim</div>`;
    day.sorular.forEach((s, i) => h += `<button class="soru" data-s="${i}">${esc(s.soru)}<span>›</span></button>`);
  }
  $("#liste").innerHTML = h;
  $("#liste").querySelectorAll(".konu").forEach(b => b.onclick = () => konuAc(day.konular[+b.dataset.i]));
  $("#liste").querySelectorAll(".soru").forEach(b => b.onclick = () => soruAc(day.sorular[+b.dataset.s]));
}

async function gunYukle(fn) {
  $("#liste").innerHTML = '<div class="load">Konular alınıyor…</div>';
  try { day = await fn(); } catch (e) { $("#liste").innerHTML = `<div class="err">${esc(e.message)}<br><br><button class="btn" id="tekrar">Tekrar dene</button></div>`; $("#tekrar").onclick = () => gunYukle(bugun); return; }
  gecmisModu = day.kaynak === "gecmis";
  if (!gecmisModu) sonKontrol = Date.now();
  listeCiz();
}

async function konuAc(k) {
  aktif = k; goster("detay");
  const el = $("#detay");
  el.innerHTML = `<div class="dt"><h2>${esc(k.baslik)}</h2><span class="meta2">${esc(k.ayet_sayisi)}</span></div><div class="load">Ayetler yükleniyor…</div>`;
  let d;
  try { d = await onbellekli("topics", k.url, konuSayfasi); }
  catch (e) { if (aktif === k) el.querySelector(".load").outerHTML = `<div class="err">${esc(e.message)}</div>`; return; }
  if (aktif !== k) return;
  let h = `<div class="dt"><h2>${esc(k.baslik)}</h2><span class="meta2">${d.ayetler.length} ayet</span></div>`;
  if (d.ayetler.length > 3) h += `<input type="search" id="ara" placeholder="Mealde ara…">`;
  d.ayetler.forEach((a, j) => h += `<article class="ayet" data-t="${esc((a.meal + " " + a.referans).toLocaleLowerCase("tr"))}">
    <div class="ref">${esc(a.referans)}<span class="n">${j + 1}/${d.ayetler.length}</span></div>
    <div class="ar" lang="ar">${esc(a.arapca)}</div>
    <div class="ml">${esc(a.meal)}</div>
    <div class="acts">${a.tefsir_url ? `<button class="pri" data-tef="${esc(a.tefsir_url)}">Tefsir</button>` : ""}
      <button data-kop>Paylaş</button><button data-ac="${esc(a.meal_url)}">Mealler ↗</button></div>
    <div class="tefbox"></div></article>`);
  el.innerHTML = h;
  el.querySelectorAll("[data-tef]").forEach(b => b.onclick = () => tefsirAc(b));
  el.querySelectorAll("[data-ac]").forEach(b => b.onclick = () => disariAc(b.dataset.ac));
  el.querySelectorAll("[data-kop]").forEach(b => b.onclick = () => paylas(b));
  const ara = $("#ara");
  if (ara) ara.oninput = () => { const q = ara.value.toLocaleLowerCase("tr"); el.querySelectorAll(".ayet").forEach(x => x.style.display = x.dataset.t.includes(q) ? "" : "none"); };
}

async function tefsirAc(b) {
  const box = b.closest(".ayet").querySelector(".tefbox");
  if (box.innerHTML) { box.innerHTML = ""; b.textContent = "Tefsir"; return; }
  box.innerHTML = '<div class="load">Tefsir yükleniyor…</div>';
  try {
    const t = await onbellekli("tefsir", b.dataset.tef, tefsirSayfasi);
    let h = `<div class="tef"><h4>${esc(t.baslik || "TEFSİR")}</h4>${esc(t.tefsir || "Bu ayet için tefsir metni bulunamadı.")}`;
    if (t.kaynak) h += `<div class="src">Kaynak: ${esc(t.kaynak)}</div>`;
    [["hakkinda", "Sûre hakkında"], ["konusu", "Sûrenin konusu"], ["nuzul", "Nüzul sebebi"]].forEach(([k, l]) => { if (t[k]) h += `<details><summary>${l}</summary>${esc(t[k])}</details>`; });
    box.innerHTML = h + "</div>"; b.textContent = "Tefsiri kapat";
  } catch (e) { box.innerHTML = `<div class="err">${esc(e.message)}</div>`; }
}

async function paylas(b) {
  const a = b.closest(".ayet");
  const metin = a.querySelector(".ref").firstChild.textContent.trim() + "\n" + a.querySelector(".ar").textContent + "\n" + a.querySelector(".ml").textContent;
  try {
    if (navigator.share) await navigator.share({ text: metin });
    else { await navigator.clipboard.writeText(metin); toast("Kopyalandı ✓"); }
  } catch (e) {}
}

async function soruAc(s) {
  aktif = { ...s, baslik: "Soru" }; const ben = aktif; goster("detay");
  const el = $("#detay");
  el.innerHTML = `<div class="dt"><h2>${esc(s.soru)}</h2></div><div class="load">Cevap yükleniyor…</div>`;
  try {
    const d = await onbellekli("sorular", s.url, soruSayfasi); if (aktif !== ben) return;
    el.innerHTML = `<div class="dt"><h2>${esc(s.soru)}</h2></div><div class="ayet cevap">${esc(d.cevap || "Cevap okunamadı.")}</div>
      <button class="btn" id="sitede">Sitede aç ↗</button>`;
    $("#sitede").onclick = () => disariAc(s.url);
  } catch (e) { el.querySelector(".load").outerHTML = `<div class="err">${esc(e.message)}</div>`; }
}

// ---------------------------------------------------------------- otomatik güncelleme
async function kontrol() {
  if (gecmisModu) return;
  sonKontrol = Date.now();
  let yeni; try { yeni = await bugun(); } catch (e) { return; }
  const degisti = imza(yeni) !== imza(day), eskiHata = day && day.hata;
  day = yeni;
  if (degisti || eskiHata) { listeCiz(); if (degisti && !yeni.hata) toast("Günün konuları güncellendi ✓"); }
  else meta();
}
let acilisGunu = bugunStr();
function belki() {
  if (Date.now() - sonKontrol > 10 * 60 * 1000 || bugunStr() !== acilisGunu) { acilisGunu = bugunStr(); kontrol(); }
}
setInterval(kontrol, KONTROL_DK * 60 * 1000);
setInterval(() => { if (bugunStr() !== acilisGunu) belki(); }, 60 * 1000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) belki(); });

// ---------------------------------------------------------------- başlat
function geri() { if (gorunum !== "liste") { aktif = null; goster("liste"); return true; } return false; }
$("#geri").onclick = geri;
$("#gecmis").onchange = e => {
  const c = oku(), d = e.target.value;
  gunYukle(e.target.selectedIndex === 0 ? bugun : async () => ({ tarih: d, kaynak: "gecmis", ...c.days[d] }));
};
if (NATIVE) {
  App.addListener("backButton", () => { if (!geri()) App.minimizeApp(); });
  App.addListener("resume", belki);
}
// Önce kayıtlı veriyi anında göster, sonra siteden güncelle
(function () {
  const c = oku(), gunler = Object.keys(c.days || {}).sort();
  if (gunler.length) {
    const son = gunler[gunler.length - 1];
    day = { tarih: son, kaynak: son === bugunStr() ? "canli" : "cevrimdisi", kontrol: c.days[son].alindi, ...c.days[son] };
    listeCiz();
    $("#meta").textContent = "Siteden kontrol ediliyor…";
    kontrol();
  } else gunYukle(bugun);
})();
