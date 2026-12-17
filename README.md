# Ortak Kullanım

Arkadaşlarla aynı bilgisayarı ortak kontrol etmeyi sağlayan, düşük gecikmeli web tabanlı "Ortak Masaüstü Kontrol" (co-browsing / remote desktop) uygulaması.

- Ana bilgisayar (host): Python + FastAPI + WebSocket
- Ekran yakalama: `mss` + `Pillow` (JPEG stream)
- Fare & klavye kontrolü: `pynput`
- İstemci: kurulum gerektirmeyen tek dosyalık HTML5/CSS3/Vanilla JS arayüz (Canvas tabanlı, dokunmatik uyumlu)

Ayrıntılar `README.md` içinde.
