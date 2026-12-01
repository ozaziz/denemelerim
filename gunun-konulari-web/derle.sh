#!/usr/bin/env bash
# Web sürümünü site/ klasörüne derler (mobil uygulamayla aynı arayüz kodu).
set -euo pipefail
SITE=${1:-"$(dirname "$0")/site"}
mkdir -p "$SITE/fonts"
SITE=$(cd "$SITE" && pwd)   # çağrılan yere göre mutlak yol
cd "$(dirname "$0")"
M=../gunun-konulari-mobil
(cd $M && npx esbuild src/app.js --bundle --minify --format=iife --target=es2019 --define:WEB_SURUMU=true --outfile="$SITE/app.js")
cp $M/node_modules/@fontsource/amiri/files/amiri-arabic-400-normal.woff2 "$SITE/fonts/amiri-400.woff2"
cp $M/node_modules/@fontsource/amiri/files/amiri-arabic-700-normal.woff2 "$SITE/fonts/amiri-700.woff2"
cp public/* "$SITE/"
sed -i "s/__SURUM__/$(date +%s)/" "$SITE/sw.js"
python3 - "$M/www/index.html" "$SITE/index.html" <<'PY'
import sys
s = open(sys.argv[1], encoding="utf-8").read()
s = s.replace("</head>", """<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="icon" href="icon-192.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Günün Konuları">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="theme-color" content="#1f6b4f">
<style>
#kur{margin:10px 14px 0;padding:12px 14px;border-radius:12px;background:var(--accent-soft);border:1px solid var(--accent);font-size:14px;display:flex;gap:10px;align-items:flex-start}
#kur b{color:var(--accent)} #kur button{margin-left:auto;background:none;border:none;font-size:20px;color:var(--muted);line-height:1}
.pay{display:inline-block;border:1px solid currentColor;border-radius:4px;padding:0 4px;font-size:12px}
</style>
</head>""")
s = s.replace('<div id="meta"></div>', """<div id="kur" hidden><div><b>Uygulama gibi kullanın:</b> <span id="kurmetin"></span></div><button aria-label="Kapat">×</button></div>
<div id="meta"></div>""")
s = s.replace("</body>", """<script>
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
(function(){
  var standalone = window.navigator.standalone || matchMedia("(display-mode: standalone)").matches;
  var kapali = false; try { kapali = localStorage.getItem("kur_kapali") === "1"; } catch(e) {}
  if (standalone || kapali) return;
  var ios = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  var t = ios ? 'Safari\\'de alttaki <span class="pay">Paylaş ⬆</span> düğmesine, sonra <b>Ana Ekrana Ekle</b>\\'ye dokunun.'
              : 'Tarayıcı menüsünden (⋮) <b>Ana ekrana ekle</b> / <b>Uygulamayı yükle</b>\\'ye dokunun.';
  var k = document.getElementById("kur"); document.getElementById("kurmetin").innerHTML = t; k.hidden = false;
  k.querySelector("button").onclick = function(){ k.hidden = true; try { localStorage.setItem("kur_kapali","1"); } catch(e) {} };
})();
</script>
</body>""")
open(sys.argv[2], "w", encoding="utf-8").write(s)
PY
echo "Derlendi: $SITE"
