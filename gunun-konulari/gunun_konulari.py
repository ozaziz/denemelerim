#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Günün Konuları — kuranvemeali.com masaüstü penceresi
====================================================

kuranvemeali.com ana sayfasındaki "GÜNÜN KONULARI" bölümünü her açılışta
canlı olarak okur ve alt içerikleriyle (ayetler, Arapça metin, meal, tefsir)
birlikte küçük bir pencerede gösterir.

Yalnızca Python 3.8+ standart kütüphanesi kullanılır; kurulum gerekmez.
Çalıştırma:  python gunun_konulari.py   (Windows'ta Baslat.bat'a çift tıklayın)

Pencere Edge/Chrome "uygulama modu"nda açılır (adres çubuğu olmadan).
Pencere kapatıldıktan kısa süre sonra program kendiliğinden kapanır.
"""

import html
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SITE = "https://www.kuranvemeali.com"
ALLOWED_HOSTS = {"www.kuranvemeali.com", "kuranvemeali.com"}
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) GununKonulari/1.0"
CACHE_FILE = Path.home() / ".gunun_konulari_cache.json"
IDLE_EXIT_SECONDS = 45  # pencere kapandıktan sonra bu süre içinde kapanır

_cache_lock = threading.Lock()
_last_ping = time.time()


# --------------------------------------------------------------------------
# Yardımcılar
# --------------------------------------------------------------------------
def fetch(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError("Yalnızca kuranvemeali.com adresleri okunabilir.")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "tr"})
    with urllib.request.urlopen(req, timeout=20) as r:
        body = r.read().decode("utf-8", errors="replace")
    # Site bazı tefsir sayfalarında meta-refresh ile grup başına yönlendiriyor.
    m = re.match(r'\s*<meta http-equiv="refresh" content="0;URL=([^"]+)"', body, re.I)
    if m and m.group(1) != url:
        return fetch(m.group(1))
    return body


def strip_tags(s: str) -> str:
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"</p\s*>", "\n\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    s = re.sub(r" *\n *", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    s = re.sub(r"(?<!\n)\n(?!\n)", " ", s)  # kaynaktaki satır içi kırılmaları birleştir
    s = re.sub(r"\n\n\s+", "\n\n", s).replace("\xa0", " ")
    return re.sub(r"[ ]{2,}", " ", s).strip()


def load_cache() -> dict:
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"days": {}, "topics": {}, "tefsir": {}}


def save_cache(c: dict) -> None:
    try:
        CACHE_FILE.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


# --------------------------------------------------------------------------
# Ayrıştırıcılar (sitenin HTML yapısına göre)
# --------------------------------------------------------------------------
def parse_home(body: str) -> dict:
    """GÜNÜN KONULARI ve SORULARLA KUR'AN bölümlerini çıkarır."""
    start = body.find("GÜNÜN KONULARI")
    if start < 0:
        raise RuntimeError("Ana sayfada 'GÜNÜN KONULARI' bölümü bulunamadı (site yapısı değişmiş olabilir).")
    sorular_at = body.find("SORULARLA KUR", start)
    block = body[start:sorular_at if sorular_at > 0 else start + 8000]

    konular = []
    for m in re.finditer(
        r'<h4>\s*<a href="([^"]+)">(.*?)</a>\s*</h4>\s*<p>(.*?)</p>', block, re.S
    ):
        konular.append({
            "url": m.group(1).strip(),
            "baslik": strip_tags(m.group(2)),
            "ayet_sayisi": strip_tags(m.group(3)),
        })

    sorular = []
    if sorular_at > 0:
        sblock = body[sorular_at:body.find("</section>", sorular_at)]
        for m in re.finditer(r'<a href="(https?://[^"]+/soru/[^"]+)">(.*?)</a>', sblock, re.S):
            sorular.append({"url": m.group(1), "soru": strip_tags(m.group(2))})

    if not konular:
        raise RuntimeError("Günün konuları okunamadı (site yapısı değişmiş olabilir).")
    return {"konular": konular, "sorular": sorular}


def parse_topic(body: str) -> dict:
    title_m = re.search(r'<h4 class="panel-title">\s*(.*?)\s*</h4>', body, re.S)
    baslik = strip_tags(title_m.group(1)) if title_m else ""
    ayetler = []
    parts = re.split(r'<div class="row" style="border-bottom:3px dashed', body)
    for p in parts[1:]:
        ref = re.search(r'<h4 class="text-center">\s*<a href="([^"]+)">\s*(.*?)\s*</a>', p, re.S)
        ar = re.search(r'<div class="arapca[^"]*">(.*?)</div>', p, re.S)
        meal = re.search(r'<div class="text-info"[^>]*>(.*?)</div>', p, re.S)
        tefsir = re.search(r'href="([^"]+-ayeti-tefsiri)"', p)
        sure = re.search(r'href="([^"]+-suresi)"', p)
        if not ref:
            continue
        ayetler.append({
            "referans": strip_tags(ref.group(2)),
            "meal_url": ref.group(1),
            "arapca": strip_tags(ar.group(1)) if ar else "",
            "meal": strip_tags(meal.group(1)) if meal else "",
            "tefsir_url": tefsir.group(1) if tefsir else "",
            "sure_url": sure.group(1) if sure else "",
        })
    return {"baslik": baslik, "ayetler": ayetler}


def parse_tefsir(body: str) -> dict:
    out = {"baslik": "", "tefsir": "", "kaynak": "", "hakkinda": "", "konusu": "", "nuzul": ""}
    h = re.search(r"<h3>(.*?)</h3>", body, re.S)
    out["baslik"] = strip_tags(h.group(1)) if h else ""
    t = re.search(r'TEFSİR:</h4>(.*?)<div class="alert alert-warning">', body, re.S)
    if t:
        chunk = t.group(1)
        k = re.search(r"<h5>\s*Kaynak:(.*?)</h5>", chunk, re.S)
        if k:
            out["kaynak"] = strip_tags(k.group(1))
            chunk = chunk[: k.start()]
        out["tefsir"] = strip_tags(chunk)
    for key, label in (("hakkinda", "Hakkında"), ("konusu", "Konusu"), ("nuzul", "Nuzül Sebebi")):
        m = re.search(r"<h4>[^<]*Sûresi " + label + r"</h4>(.*?)</div>", body, re.S)
        if m:
            out[key] = strip_tags(m.group(1))
    return out


def parse_soru(body: str) -> dict:
    # Soru sayfası: başlık + cevap paragrafı (yapı basit; geniş tutuyoruz)
    h = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S) or re.search(r"<h3[^>]*>(.*?)</h3>", body, re.S)
    cevap = ""
    m = re.search(r'<section id="about">(.*?)</section>', body, re.S)
    if m:
        cevap = strip_tags(re.sub(r"<(script|style|form)[^>]*>.*?</\1>", "", m.group(1), flags=re.S))
    cevap = cevap.split("DİĞER SORULAR")[0]
    m2 = re.search(r"CEVAP:\s*(.*)", cevap, re.S)
    if m2:
        cevap = m2.group(1)
    return {"baslik": strip_tags(h.group(1)) if h else "", "cevap": cevap.strip()[:4000]}


# --------------------------------------------------------------------------
# Veri katmanı (önbellekli)
# --------------------------------------------------------------------------
def get_today() -> dict:
    """Her çağrıda siteyi canlı kontrol eder; ulaşılamazsa son kaydı döndürür."""
    today = date.today().isoformat()
    now = datetime.now().strftime("%H:%M")
    try:
        data = parse_home(fetch(SITE + "/"))
        with _cache_lock:
            c = load_cache()
            old = c.get("days", {}).get(today)
            same = old and [k["url"] for k in old["konular"]] == [k["url"] for k in data["konular"]]
            data["alindi"] = old.get("alindi", now) if same else now
            c.setdefault("days", {})[today] = data
            save_cache(c)
        return {"tarih": today, "kaynak": "canli", "kontrol": now, **data,
                "gecmis": sorted(c["days"].keys(), reverse=True)}
    except Exception as e:
        with _cache_lock:
            c = load_cache()
        days = c.get("days", {})
        if days:
            last = sorted(days.keys())[-1]
            return {"tarih": last, "kaynak": "cevrimdisi", "hata": str(e), "kontrol": now, **days[last],
                    "gecmis": sorted(days.keys(), reverse=True)}
        raise


def get_day(d: str) -> dict:
    c = load_cache()
    if d not in c.get("days", {}):
        raise KeyError("Bu güne ait kayıt yok.")
    return {"tarih": d, "kaynak": "gecmis", **c["days"][d], "gecmis": sorted(c["days"].keys(), reverse=True)}


def cached(kind: str, url: str, parser):
    with _cache_lock:
        c = load_cache()
    if url in c.get(kind, {}):
        return c[kind][url]
    data = parser(fetch(url))
    with _cache_lock:
        c = load_cache()
        c.setdefault(kind, {})[url] = data
        # Önbellek şişmesin
        if len(c[kind]) > 400:
            for k in list(c[kind].keys())[:100]:
                del c[kind][k]
        save_cache(c)
    return data


# --------------------------------------------------------------------------
# Yerel sunucu
# --------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        raw = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _json(self, fn):
        try:
            self._send(200, json.dumps(fn(), ensure_ascii=False))
        except Exception as e:
            self._send(502, json.dumps({"hata": str(e)}, ensure_ascii=False))

    def do_GET(self):
        global _last_ping
        _last_ping = time.time()
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        arg = lambda k: (q.get(k) or [""])[0]
        if u.path == "/":
            self._send(200, UI_HTML, "text/html; charset=utf-8")
        elif u.path == "/api/bugun":
            self._json(get_today)
        elif u.path == "/api/gun":
            self._json(lambda: get_day(arg("d")))
        elif u.path == "/api/konu":
            self._json(lambda: cached("topics", arg("url"), parse_topic))
        elif u.path == "/api/tefsir":
            self._json(lambda: cached("tefsir", arg("url"), parse_tefsir))
        elif u.path == "/api/soru":
            self._json(lambda: cached("sorular", arg("url"), parse_soru))
        elif u.path == "/api/ping":
            self._send(200, "{}")
        elif u.path == "/api/ac":
            url = arg("url")
            if urllib.parse.urlparse(url).hostname in ALLOWED_HOSTS:
                webbrowser.open(url)
            self._send(200, "{}")
        else:
            self._send(404, "{}")


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def find_app_browser():
    cands = []
    if sys.platform.startswith("win"):
        for base in (os.environ.get("PROGRAMFILES(X86)"), os.environ.get("PROGRAMFILES"), os.environ.get("LOCALAPPDATA")):
            if base:
                cands += [Path(base) / "Microsoft/Edge/Application/msedge.exe",
                          Path(base) / "Google/Chrome/Application/chrome.exe"]
    elif sys.platform == "darwin":
        cands += [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                  Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    for c in cands:
        if c.exists():
            return str(c)
    for name in ("microsoft-edge", "google-chrome", "chromium", "chromium-browser"):
        p = shutil.which(name)
        if p:
            return p
    return None


def open_window(url: str) -> None:
    b = find_app_browser()
    if b:
        profile = Path.home() / ".gunun_konulari_profile"
        try:
            subprocess.Popen([b, f"--app={url}", "--window-size=1180,800",
                              f"--user-data-dir={profile}", "--no-first-run"])
            return
        except Exception:
            pass
    webbrowser.open(url)


def main():
    port = free_port()
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"Günün Konuları çalışıyor: {url}  (kapatmak için pencereyi kapatın veya Ctrl+C)")
    open_window(url)
    try:
        while True:
            time.sleep(5)
            if time.time() - _last_ping > IDLE_EXIT_SECONDS:
                break
    except KeyboardInterrupt:
        pass
    srv.shutdown()


# --------------------------------------------------------------------------
# Arayüz
# --------------------------------------------------------------------------
UI_HTML = r"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Günün Konuları</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#f6f1e7; --panel:#fffdf8; --ink:#2b2620; --muted:#7a6f60; --line:#e6dccb;
  --accent:#1f6b4f; --accent-soft:#e3f0ea; --gold:#b08a3e; --arabic:#16533c;
  --shadow:0 1px 2px rgba(60,40,10,.06),0 4px 14px rgba(60,40,10,.06);
}
@media (prefers-color-scheme: dark){
  :root{ --bg:#16140f; --panel:#201d17; --ink:#ece5d8; --muted:#a69a87; --line:#352f25;
    --accent:#5fbf95; --accent-soft:#1f3329; --gold:#d6b06a; --arabic:#8fd9b6;
    --shadow:0 1px 2px rgba(0,0,0,.4),0 4px 14px rgba(0,0,0,.3); }
}
*{box-sizing:border-box}
html,body{height:100%;margin:0}
body{background:var(--bg);color:var(--ink);font:15px/1.55 "Source Sans 3","Segoe UI",system-ui,sans-serif;
  display:grid;grid-template-columns:320px 1fr;grid-template-rows:auto 1fr}
header{grid-column:1/-1;display:flex;align-items:center;gap:12px;padding:12px 18px;border-bottom:1px solid var(--line);background:var(--panel)}
header h1{font-size:18px;margin:0;letter-spacing:.3px}
header h1 span{color:var(--gold)}
.meta{color:var(--muted);font-size:13px}
.sp{flex:1}
select,button{font:inherit;font-size:13px;color:var(--ink);background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:6px 10px;cursor:pointer}
button:hover{border-color:var(--accent)}
aside{border-right:1px solid var(--line);overflow:auto;padding:14px}
main{overflow:auto;padding:18px 26px 40px}
.sec{font-size:11px;font-weight:700;letter-spacing:1.2px;color:var(--muted);text-transform:uppercase;margin:6px 4px 10px}
.konu{display:block;width:100%;text-align:left;background:var(--panel);border:1px solid var(--line);border-radius:12px;
  padding:14px 16px;margin-bottom:10px;box-shadow:var(--shadow);transition:transform .08s}
.konu:hover{transform:translateY(-1px)}
.konu.on{border-color:var(--accent);background:var(--accent-soft)}
.konu b{display:block;font-size:16px}
.konu small{color:var(--muted)}
.badge{float:right;background:var(--accent);color:#fff;border-radius:99px;font-size:12px;padding:1px 9px;margin-top:2px}
.soru{display:block;width:100%;text-align:left;background:none;border:none;border-bottom:1px dashed var(--line);border-radius:0;padding:9px 4px;font-size:14px}
.soru:hover{color:var(--accent)}
.empty{color:var(--muted);text-align:center;margin-top:20vh}
.tt{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin:0 0 16px}
.tt h2{margin:0;font-size:24px}
.ayet{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px 20px;margin-bottom:14px;box-shadow:var(--shadow)}
.ref{display:flex;align-items:center;gap:8px;font-weight:700;color:var(--gold);font-size:14px;margin-bottom:8px}
.ref .n{margin-left:auto;color:var(--muted);font-weight:400;font-size:12px}
.ar{font-family:"Amiri","Traditional Arabic","Scheherazade New",serif;font-size:27px;line-height:2;direction:rtl;text-align:right;color:var(--arabic)}
.ml{margin-top:8px;font-size:16px}
.acts{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}
.acts button{font-size:12px;padding:4px 10px}
.acts button.pri{background:var(--accent);border-color:var(--accent);color:#fff}
.tef{margin-top:12px;padding:14px 16px;border-left:3px solid var(--accent);background:var(--bg);border-radius:0 10px 10px 0;white-space:pre-wrap;font-size:14.5px}
.tef h4{margin:0 0 6px;font-size:13px;color:var(--accent);letter-spacing:.5px}
.tef details{margin-top:10px}
.tef summary{cursor:pointer;color:var(--muted);font-size:13px}
.src{color:var(--muted);font-size:12px;margin-top:8px}
.err{background:#fde8e4;color:#8a2a17;border-radius:10px;padding:10px 14px;margin-bottom:12px}
@media (prefers-color-scheme: dark){.err{background:#3a1f19;color:#f3b8a8}}
.load{color:var(--muted);padding:8px}
#toast{position:fixed;right:18px;bottom:18px;background:var(--accent);color:#fff;padding:10px 16px;border-radius:10px;box-shadow:var(--shadow);opacity:0;transform:translateY(8px);transition:.25s;pointer-events:none}
#toast.on{opacity:1;transform:none}
input[type=search]{font:inherit;font-size:13px;border:1px solid var(--line);background:var(--bg);color:var(--ink);border-radius:8px;padding:6px 10px;min-width:180px}
@media (max-width:760px){body{grid-template-columns:1fr;grid-template-rows:auto auto 1fr}aside{border-right:none;border-bottom:1px solid var(--line);max-height:40vh}main{padding:16px}}
</style>
</head>
<body>
<header>
  <h1>☪ Günün <span>Konuları</span></h1>
  <span class="meta" id="meta">Yükleniyor…</span>
  <span class="sp"></span>
  <select id="gecmis" title="Önceki günler"></select>
</header>
<aside id="side"><div class="load">Konular alınıyor…</div></aside>
<div id="toast"></div>
<main id="main"><div class="empty">Soldan bir konu seçin.</div></main>
<script>
const $ = s => document.querySelector(s);
const esc = s => (s||"").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const api = async (p) => { const r = await fetch(p); const j = await r.json(); if (!r.ok) throw new Error(j.hata||"Hata"); return j; };
let day = null, aktif = null;
setInterval(() => fetch("/api/ping").catch(()=>{}), 10000);

function fmtDate(d){ try{ return new Date(d+"T12:00").toLocaleDateString("tr-TR",{weekday:"long",day:"numeric",month:"long",year:"numeric"}) }catch(e){ return d } }

const KONTROL_DK = 30;          // pencere açıkken kaç dakikada bir siteye bakılsın
let sonKontrol = 0, gecmisGosteriliyor = false;
const imza = d => d ? d.tarih + "|" + d.konular.map(k => k.url).join(",") : "";

function toast(t){ const e=$("#toast"); e.textContent=t; e.classList.add("on"); setTimeout(()=>e.classList.remove("on"),4000); }

function meta(){
  const k = {canli:"siteden kontrol edildi", cevrimdisi:"çevrimdışı — son kayıt gösteriliyor", gecmis:"geçmiş kayıt"}[day.kaynak]||"";
  $("#meta").textContent = `${fmtDate(day.tarih)} · ${k}` + (day.kaynak!=="gecmis" && day.kontrol ? ` (son kontrol ${day.kontrol})` : "");
}

function render(keepUrl){
  meta();
  $("#gecmis").innerHTML = day.gecmis.map(d => `<option value="${d}" ${d===day.tarih?"selected":""}>${d}</option>`).join("");
  let h = "";
  if (day.hata) h += `<div class="err">Siteye ulaşılamadı: ${esc(day.hata)}<br>İnternet gelince otomatik denenecek.</div>`;
  h += '<div class="sec">Günün konuları</div>';
  day.konular.forEach((k,i) => h += `<button class="konu" data-i="${i}"><span class="badge">${esc(k.ayet_sayisi)}</span><b>${esc(k.baslik)}</b><small>ile ilgili ayetler</small></button>`);
  if (day.sorular && day.sorular.length){
    h += '<div class="sec" style="margin-top:18px">Sorularla Kur\'an-ı Kerim</div>';
    day.sorular.forEach((s,i) => h += `<button class="soru" data-s="${i}">› ${esc(s.soru)}</button>`);
  }
  $("#side").innerHTML = h;
  $("#side").querySelectorAll(".konu").forEach(b => b.onclick = () => openKonu(+b.dataset.i));
  $("#side").querySelectorAll(".soru").forEach(b => b.onclick = () => openSoru(+b.dataset.s));
  const ki = day.konular.findIndex(k => k.url === keepUrl), si = (day.sorular||[]).findIndex(s => s.url === keepUrl);
  if (ki >= 0) mark(document.querySelector(`.konu[data-i="${ki}"]`));
  else if (si >= 0) mark(document.querySelector(`.soru[data-s="${si}"]`));
  else if (day.konular.length) openKonu(0);
}

async function loadDay(path){
  $("#side").innerHTML = '<div class="load">Konular alınıyor…</div>';
  try { day = await api(path); } catch(e){ $("#side").innerHTML = `<div class="err">${esc(e.message)}</div>`; $("#meta").textContent=""; return; }
  gecmisGosteriliyor = day.kaynak === "gecmis";
  if (!gecmisGosteriliyor) sonKontrol = Date.now();
  render();
}

// Pencere açıkken arka planda siteyi kontrol eder; değişiklik varsa kendiliğinden günceller.
async function kontrol(){
  if (gecmisGosteriliyor) return;
  sonKontrol = Date.now();
  let yeni; try { yeni = await api("/api/bugun"); } catch(e){ return; }
  const degisti = imza(yeni) !== imza(day);
  const eskiHata = day && day.hata;
  day = yeni;
  if (degisti || eskiHata) { render(aktif && aktif.url); if (degisti && !yeni.hata) toast("Günün konuları güncellendi ✓"); }
  else meta();
}
setInterval(kontrol, KONTROL_DK*60*1000);
// Bilgisayar uykudan uyanınca / pencereye dönülünce, son kontrolden 10 dk geçtiyse ya da gün değiştiyse kontrol et
const bugun = () => new Date().toLocaleDateString("sv");
let acilisGunu = bugun();
const belki = () => { if (Date.now()-sonKontrol > 10*60*1000 || bugun() !== acilisGunu) { acilisGunu = bugun(); kontrol(); } };
window.addEventListener("focus", belki);
document.addEventListener("visibilitychange", () => { if (!document.hidden) belki(); });
setInterval(() => { if (bugun() !== acilisGunu) belki(); }, 60*1000);

function mark(sel){ document.querySelectorAll(".konu,.soru").forEach(x=>x.classList.remove("on")); if(sel) sel.classList.add("on"); }

async function openKonu(i){
  const k = day.konular[i]; aktif = k;
  mark(document.querySelector(`.konu[data-i="${i}"]`));
  $("#main").innerHTML = `<div class="tt"><h2>${esc(k.baslik)}</h2><span class="meta">${esc(k.ayet_sayisi)}</span></div><div class="load">Ayetler yükleniyor…</div>`;
  let d; try { d = await api("/api/konu?url="+encodeURIComponent(k.url)); } catch(e){ $("#main").querySelector(".load").outerHTML = `<div class="err">${esc(e.message)}</div>`; return; }
  if (aktif !== k) return;
  let h = `<div class="tt"><h2>${esc(k.baslik)}</h2><span class="meta">${d.ayetler.length} ayet</span><span class="sp"></span>
    <input type="search" id="ara" placeholder="Mealde ara…"><button onclick="ac('${esc(k.url)}')">Sitede aç ↗</button></div><div id="list">`;
  d.ayetler.forEach((a,j) => h += `<article class="ayet" data-t="${esc((a.meal+" "+a.referans).toLocaleLowerCase("tr"))}">
    <div class="ref">📖 ${esc(a.referans)}<span class="n">${j+1} / ${d.ayetler.length}</span></div>
    <div class="ar">${esc(a.arapca)}</div>
    <div class="ml">${esc(a.meal)}</div>
    <div class="acts">${a.tefsir_url?`<button class="pri" data-tef="${esc(a.tefsir_url)}">Tefsiri göster</button>`:""}
      <button onclick="kopyala(this)">Kopyala</button>
      <button onclick="ac('${esc(a.meal_url)}')">Meal karşılaştır ↗</button>
      ${a.sure_url?`<button onclick="ac('${esc(a.sure_url)}')">Sûreye git ↗</button>`:""}</div>
    <div class="tefbox"></div></article>`);
  h += "</div>";
  $("#main").innerHTML = h; $("#main").scrollTop = 0;
  $("#main").querySelectorAll("[data-tef]").forEach(b => b.onclick = () => tefsir(b));
  $("#ara").oninput = e => { const q = e.target.value.toLocaleLowerCase("tr"); document.querySelectorAll(".ayet").forEach(x => x.style.display = x.dataset.t.includes(q) ? "" : "none"); };
}

async function tefsir(b){
  const box = b.closest(".ayet").querySelector(".tefbox");
  if (box.innerHTML){ box.innerHTML = ""; b.textContent = "Tefsiri göster"; return; }
  box.innerHTML = '<div class="load">Tefsir yükleniyor…</div>';
  try{
    const t = await api("/api/tefsir?url="+encodeURIComponent(b.dataset.tef));
    let h = `<div class="tef"><h4>${esc(t.baslik||"TEFSİR")}</h4>${esc(t.tefsir||"Bu ayet için tefsir metni bulunamadı.")}`;
    if (t.kaynak) h += `<div class="src">Kaynak: ${esc(t.kaynak)}</div>`;
    [["hakkinda","Sûre hakkında"],["konusu","Sûrenin konusu"],["nuzul","Nüzul sebebi"]].forEach(([k,l]) => { if(t[k]) h += `<details><summary>${l}</summary>${esc(t[k])}</details>`; });
    box.innerHTML = h + "</div>"; b.textContent = "Tefsiri gizle";
  }catch(e){ box.innerHTML = `<div class="err">${esc(e.message)}</div>`; }
}

async function openSoru(i){
  const s = day.sorular[i]; aktif = s;
  mark(document.querySelector(`.soru[data-s="${i}"]`));
  $("#main").innerHTML = `<div class="tt"><h2>${esc(s.soru)}</h2></div><div class="load">Cevap yükleniyor…</div>`;
  try{
    const d = await api("/api/soru?url="+encodeURIComponent(s.url)); if (aktif !== s) return;
    $("#main").innerHTML = `<div class="tt"><h2>${esc(s.soru)}</h2><span class="sp"></span><button onclick="ac('${esc(s.url)}')">Sitede aç ↗</button></div>
      <div class="ayet" style="white-space:pre-wrap">${esc(d.cevap||"Cevap metni okunamadı; sitede açabilirsiniz.")}</div>`;
  }catch(e){ $("#main").querySelector(".load").outerHTML = `<div class="err">${esc(e.message)}</div>`; }
}

function ac(u){ fetch("/api/ac?url="+encodeURIComponent(u)); }
function kopyala(b){ const a = b.closest(".ayet"); const t = a.querySelector(".ref").firstChild.textContent.trim()+"\n"+a.querySelector(".ar").textContent+"\n"+a.querySelector(".ml").textContent;
  navigator.clipboard.writeText(t).then(()=>{ b.textContent="Kopyalandı ✓"; setTimeout(()=>b.textContent="Kopyala",1500); }); }

$("#gecmis").onchange = e => loadDay(e.target.selectedIndex === 0 ? "/api/bugun" : "/api/gun?d="+e.target.value);
loadDay("/api/bugun");
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
