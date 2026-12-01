#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
kuranvemeali.com "GÜNÜN KONULARI" verisini okuyup web uygulaması için JSON hazırlar.
GitHub Actions bunu birkaç saatte bir çalıştırır.  Kullanım:  python veri_guncelle.py <cikis_klasoru>

- veri/bugun.json        : bugünün konuları + tüm ayetler, tefsirler ve soru cevapları (depoya kaydedilir)
- veri/gunler/<tarih>.json: geçmiş günlerin konu listesi (depoya kaydedilir)
- <cikis>/veri/...       : yayınlanacak kopya (+ guncellendi zaman damgası)
"""
import json, shutil, sys, time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent / "gunun-konulari"))
import gunun_konulari as g  # masaüstü programının ayrıştırıcıları (tek kaynak)

VERI = BURASI / "veri"
simdi = datetime.now(ZoneInfo("Europe/Istanbul"))
tarih = simdi.strftime("%Y-%m-%d")


def yaz(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def oku(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def getir(url, ayristir, onceki: dict):
    if url in onceki:
        return onceki[url]
    for deneme in range(3):
        try:
            time.sleep(0.4)  # siteyi yormamak için
            return ayristir(g.fetch(url))
        except Exception as e:
            hata = e
            time.sleep(3)
    raise hata


def main(cikis: Path):
    ana = g.parse_home(g.fetch(g.SITE + "/"))
    eski = oku(VERI / "bugun.json") or {}
    od = eski.get("detay", {})
    detay = {"topics": {}, "tefsir": {}, "sorular": {}}
    for k in ana["konular"]:
        konu = getir(k["url"], g.parse_topic, od.get("topics", {}))
        detay["topics"][k["url"]] = konu
        for a in konu["ayetler"]:
            if a["tefsir_url"]:
                try:
                    detay["tefsir"][a["tefsir_url"]] = getir(a["tefsir_url"], g.parse_tefsir, od.get("tefsir", {}))
                except Exception as e:
                    print("tefsir alınamadı:", a["tefsir_url"], e)
    for s in ana["sorular"]:
        try:
            detay["sorular"][s["url"]] = getir(s["url"], g.parse_soru, od.get("sorular", {}))
        except Exception as e:
            print("soru alınamadı:", s["url"], e)

    bugun = {"tarih": tarih, "konular": ana["konular"], "sorular": ana["sorular"], "detay": detay}
    yaz(VERI / "bugun.json", bugun)
    yaz(VERI / "gunler" / f"{tarih}.json", {"tarih": tarih, "konular": ana["konular"], "sorular": ana["sorular"]})

    hedef = cikis / "veri"
    if hedef.exists():
        shutil.rmtree(hedef)
    shutil.copytree(VERI, hedef)
    yaz(hedef / "bugun.json", {**bugun, "guncellendi": simdi.strftime("%Y-%m-%d %H:%M")})
    print(tarih, [k["baslik"] for k in ana["konular"]],
          f'{sum(len(t["ayetler"]) for t in detay["topics"].values())} ayet, {len(detay["tefsir"])} tefsir')


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else BURASI / "site"))
