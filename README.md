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

1. **Releases sayfası (önerilen):** Her `main` dalı güncellemesinde **"Ortak Kontrol — Son Sürümler"** release'i otomatik yenilenir; exe ve AppImage hep oradadır. Kalıcı sürüm için `v*` etiketi push edin (örn. `v1.0.0`), ayrı bir sürüm olarak eklenir.
2. **Actions artifacts:** Depoda `Actions > Build` işinin artifacts bölümünden indirin.
3. **Lokal derleme:**
   ```bash
   # Linux AppImage
   ./build_appimage.sh

   # Windows exe (Windows makinede)
   pip install -r requirements.txt pyinstaller
   pyinstaller Ortakkontrol.spec --noconfirm
   # -> dist/Ortakkontrol.exe
   ```

## Çalıştırma

### GUI ile (varsayılan)

```bash
python server.py
```

Bir kontrol penceresi açılır: sunucu durumu, bağlantı adresleri, bağlı kullanıcılar (renkleriyle), canlı fps göstergesi ve "Sunucuyu Başlat/Durdur" düğmesi. Pencereyi kapatmak sunucuyu durdurur. Konsoldan çalıştırmak isterseniz: `python server.py --no-gui` (Tkinter yoksa otomatik konsol moduna düşer).

### Paketli sürümler

- **Windows:** `Ortakkontrol.exe` — çift tıkla çalışır; GUI penceresi açılır (yanında konsol günlüğü de görünür).
- **Linux:** `Ortakkontrol-*.AppImage` — `chmod +x` sonrası çift tık; GUI penceresi açılır.

### Konsol modu

```bash
python server.py --no-gui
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
| `gui.py` | Ana bilgisayar GUI'si (Tkinter: durum, kullanıcılar, fps, başlat/durdur) |
| `index.html` | Tek dosyalık istemci arayüzü (sunucu tarafından servis edilir) |
| `requirements.txt` | Python bağımlılıkları |
| `Ortakkontrol.spec` | PyInstaller paketleme yapılandırması (exe/AppImage ikisi de bunu kullanır) |
| `build_appimage.sh` | Linux AppImage derleme scripti |
| `tools/make_icon.py` | Uygulama ikonunu üretir (assets/icon.png, assets/icon.ico) |
| `.github/workflows/build.yml` | Windows exe + Linux AppImage CI derlemesi |
