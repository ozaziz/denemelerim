# Günün Konuları — Android ve iPhone uygulaması

Masaüstü programının telefon sürümü. kuranvemeali.com'daki **GÜNÜN KONULARI** bölümünü telefondan doğrudan okur:
konular → ayetler (Arapça, meal, mealde arama, paylaş) → tefsir; ayrıca "Sorularla Kur'an-ı Kerim".

**Otomatik güncellenir:** açılışta, uygulamaya her geri dönüşte (10 dk geçtiyse), açıkken 30 dakikada bir ve gün değişince siteye bakar.
İnternet yoksa son kaydedilen günü gösterir. Yenile tuşu yoktur.

## Dosyaları nereden alırım?
`main` dalına her değişiklik gönderildiğinde GitHub uygulamaları kendisi derler ve **Releases** sayfasına koyar:
https://github.com/ozaziz/denemelerim/releases/latest

- `GununKonulari.apk` → Android
- `GununKonulari.ipa` → iPhone

## Android'e kurulum
1. Telefonda https://github.com/ozaziz/denemelerim/releases/latest adresini açın, **Assets** bölümünden `GununKonulari.apk` dosyasını indirin (giriş gerekmez).
2. Dosyayı açın. "Bilinmeyen uygulamalar" izni istenirse tarayıcıya / dosya yöneticisine izin verin.
3. Kurulum bitince ana ekranda **Günün Konuları** simgesi çıkar.

## iPhone'a kurulum

> **Önerilen:** iPhone için IPA yerine web uygulamasını kullanın: Safari'de https://ozaziz.github.io/denemelerim/ → Paylaş → **Ana Ekrana Ekle**. Kurulum ve 7 günlük süre sınırı yoktur. Ayrıntı: `../gunun-konulari-web/README.md`.

### IPA ile (Mac gerekmez)
Apple, mağaza dışı uygulamaları ancak Apple hesabınızla imzalanırsa kabul eder.
1. Windows bilgisayara **Sideloadly** (sideloadly.io) ve iTunes'u (Apple sitesinden, Microsoft Store sürümü değil) kurun.
2. Releases sayfasından `GununKonulari.ipa` dosyasını bilgisayara indirin.
3. iPhone'u kabloyla bağlayın, Sideloadly'de IPA'yı seçin, Apple kimliğinizi girin, **Start**'a basın.
4. iPhone'da *Ayarlar → Genel → VPN ve Cihaz Yönetimi*'nden Apple kimliğinize güvenin. iOS 16+ için *Ayarlar → Gizlilik ve Güvenlik → Geliştirici Modu*'nu açın.

Ücretsiz Apple hesabıyla imza **7 gün** geçerlidir; Sideloadly'de aynı işlemi tekrarlamak (ya da otomatik yenilemeyi açmak) gerekir.
Kalıcı kurulum için yıllık 99$'lık Apple Developer hesabı gerekir.

## Geliştirme
```
npm ci
npm run build        # www/app.js ve yazı tiplerini üretir
```
Kod: `src/app.js` (veri okuma, önbellek, arayüz), `www/index.html` (görünüm). Derleme: `.github/workflows/mobil.yml`.
