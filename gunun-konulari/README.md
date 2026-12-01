# Günün Konuları (kuranvemeali.com)

kuranvemeali.com ana sayfasındaki **GÜNÜN KONULARI** bölümünü gösteren küçük masaüstü programı.

## Otomatik güncelleme
- Program her açıldığında siteyi kontrol eder ve güncel başlıkları getirir.
- Pencere açıkken 30 dakikada bir siteye bakar; başlıklar değiştiyse kendiliğinden yenilenir ("Günün konuları güncellendi ✓" bildirimi).
- Gece yarısı gün değişince, bilgisayar uykudan uyanınca ya da pencereye geri dönülünce de kontrol eder.
- İnternet yoksa son kaydedilen gün gösterilir; bağlantı gelince otomatik güncellenir.
- Yenile tuşu yoktur, gerek kalmadı.

- **1. seviye:** Günün 3 konusu (ör. Mali Yardımlaşma – 29 ayet)
- **2. seviye:** Konuya tıklayınca tüm ayetler: sûre/ayet no, Arapça metin, Türkçe meal, mealde arama, kopyalama
- **3. seviye:** "Tefsiri göster" → ayet tefsiri + sûre hakkında / konusu / nüzul sebebi
- Ek: "Sorularla Kur'an-ı Kerim" soruları ve cevapları
- Her günün konuları kaydedilir; üstteki tarih listesinden önceki günlere dönülebilir (listede en üstteki güne dönünce canlı görünüme geçer).

## Kurulum (Windows)
1. Python 3 kurun: https://www.python.org/downloads/ ("Add python.exe to PATH" işaretli). Başka paket gerekmez.
2. Bu klasörü bilgisayarınıza kopyalayın.
3. `Masaustune_Kisayol_Ekle.bat` dosyasına bir kez çift tıklayın → masaüstünde **Günün Konuları** simgesi oluşur.
4. Simgeye tıklayın; program Edge/Chrome uygulama penceresinde açılır. Pencereyi kapatınca program kendiliğinden kapanır.

macOS/Linux: `python3 gunun_konulari.py`

Önbellek: `~/.gunun_konulari_cache.json`
