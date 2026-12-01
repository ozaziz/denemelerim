# Günün Konuları — Web uygulaması (iPhone ve Android)

Kurulum dosyası yok, mağaza yok, süre sınırı yok. Telefonda bağlantıyı açıp ana ekrana eklemeniz yeterli:

**https://ozaziz.github.io/denemelerim/**

## iPhone
1. Bağlantıyı **Safari**'de açın.
2. Alttaki **Paylaş** (kare ve yukarı ok) düğmesine dokunun.
3. **Ana Ekrana Ekle** → **Ekle**.

## Android
1. Bağlantıyı **Chrome**'da açın.
2. Sağ üstteki **⋮** menüsünden **Ana ekrana ekle** / **Uygulamayı yükle**.

Ana ekrandaki simgeden açıldığında adres çubuğu olmadan, uygulama gibi tam ekran çalışır.

## Nasıl güncelleniyor?
- GitHub, kuranvemeali.com'u **3 saatte bir** okuyup günün konularını, tüm ayetleri, tefsirleri ve soru cevaplarını hazırlar (`veri_guncelle.py`, `.github/workflows/web.yml`).
- Uygulama açılışta, her geri dönüşte ve açıkken 30 dakikada bir bu veriyi kontrol eder; değiştiyse kendiliğinden yenilenir.
- Bir kez açıldıktan sonra internet olmadan da son günü gösterir.
- Geçmiş günler `veri/gunler/` klasöründe saklanır.

Arayüz kodu mobil uygulamayla ortaktır (`../gunun-konulari-mobil/src/app.js`), `derle.sh` web sürümünü üretir.
