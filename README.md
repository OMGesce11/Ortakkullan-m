# Ortak Kullanım — Web Tabanlı Ortak Masaüstü Kontrol

Arkadaşlarınla aynı bilgisayarı ortak kontrol etmeyi sağlayan, düşük gecikmeli bir **co-browsing / remote desktop** uygulaması. Ana bilgisayarın ekranı, aynı ağdaki (veya port yönlendirmesiyle internetten erişen) cihazların **tarayıcısına** aktarılır; herkes kendi renkli imleciyle ekranda görünür ve tıklama/klavye girişleri ana bilgisayarda gerçek olarak işlenir.

## Özellikler

- Tarayıcı üzerinden bağlantı — istemcide **kurulum yok** (Windows, Linux, Android, her modern tarayıcı)
- Düşük gecikmeli JPEG ekran akışı (WebSocket, ~24 fps, 1600px genişliğe ölçeklenir)
- Kullanıcı adı + seçilebilir imleç rengi; tüm kullanıcılara canlı sanal imleç gösterimi (isim etiketli)
- Gerçek fare tıklama, sağ tık, orta tık, tekerlek kaydırma ve klavye girişi (pynput)
- Mobil için: dokunmatik sürükleme = fare hareketi, **uzun basma = sağ tık**, sanal klavye, ESC/TAB düğmeleri
- Çoklu monitör desteği (birincil ekran), bağlı kullanıcı listesi, canlı fps göstergesi

## Mimari

```
[Ana Bilgisayar]                          [İstemciler: tarayıcı]
server.py (FastAPI + WebSocket)
 ├─ capture_loop: mss + Pillow            index.html (tek dosya)
 │   ekran → JPEG baytları  ────────────▶  Canvas (createImageBitmap)
 └─ /ws: JSON giriş olayları  ◀─────────  fare/dokunma/klavye
     pynput ile gerçek kontrol             sanal imleç overlay
```

## Kurulum (Ana Bilgisayar)

Python 3.9+ gerekir.

```bash
pip install -r requirements.txt
```

Linux (X11) için ek olarak:

```bash
sudo apt install python3-tk python3-xlib scrot
```

## Paketli Sürümler (exe / AppImage)

Python kurmadan çalıştırmak isteyenler için hazır paketler:

- **Windows:** `Ortakkontrol.exe` — çift tıklayıp çalıştırın (konsol penceresi sunucu günlüğünü gösterir).
- **Linux:** `Ortakkontrol-*.AppImage` — `chmod +x` sonrası çift tık veya `./Ortakkontrol-*.AppImage`.

Paketler iki yolla elde edilir:

1. **GitHub Actions (önerilen):** Depoda `Actions > Build` işini çalıştırın; `v*` etiketi push edilirse artifacts ve release'e otomatik eklenir.
2. **Lokal derleme:**
   ```bash
   # Linux AppImage
   ./build_appimage.sh

   # Windows exe (Windows makinede)
   pip install -r requirements.txt pyinstaller
   pyinstaller Ortakkontrol.spec --noconfirm
   # -> dist/Ortakkontrol.exe
   ```

## Çalıştırma

```bash
python server.py
```

- Ana bilgisayarda: `http://localhost:8000`
- Aynı ağdaki cihazlar: `http://<ana-bilgisayar-ip>:8000` (Windows'ta `ipconfig`, Linux'ta `ip a` ile bulun)
- İnternetten erişim için 8000 portunu yönlendirmeniz veya bir tünel (WireGuard/Tailscale önerilir) kullanmanız gerekir.

Açılan sayfada kullanıcı adınızı ve imleç renginizi seçip **Bağlan**'a basın.

## Platform Notları

- **Windows:** Ek kurulum gerekmez, doğrudan çalışır.
- **Linux:** `pynput` ve `mss` **X11** altında çalışır. **Wayland** oturumlarında ekran yakalama ve girdi enjeksiyonu kısıtlanır; oturumu X11 (Xorg) olarak başlatın.
- **Android/mobil:** "Klavye" düğmesi sistem klavyesini açar; ekran üzerinde uzun basmak sağ tık yapar. Klavye kısayolları (Ctrl+C vb.) masaüstü tarayıcıda desteklenir.
- Uygulama güvenlik duvarı sorunu yaşarsanız 8000 portuna gelen bağlantıya izin verin.

## Güvenlik Uyarısı

Bu uygulama **kimlik doğrulaması içermez**: sunucuya ulaşan herkes masaüstünü kontrol edebilir. Sadece güvenilir ağlarda ve arkadaş grubunuzla kullanın; internete açarken VPN/tünel (Tailscale, WireGuard) arkasında tutun.

## Dosyalar

| Dosya | Açıklama |
|---|---|
| `server.py` | Ana bilgisayar sunucusu (FastAPI + WebSocket + mss + pynput) |
| `index.html` | Tek dosyalık istemci arayüzü (sunucu tarafından servis edilir) |
| `requirements.txt` | Python bağımlılıkları |
| `Ortakkontrol.spec` | PyInstaller paketleme yapılandırması (exe/AppImage ikisi de bunu kullanır) |
| `build_appimage.sh` | Linux AppImage derleme scripti |
| `tools/make_icon.py` | Uygulama ikonunu üretir (assets/icon.png, assets/icon.ico) |
| `.github/workflows/build.yml` | Windows exe + Linux AppImage CI derlemesi |
