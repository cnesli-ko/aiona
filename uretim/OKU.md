# Video üretimi

Metni onaylanan bölüm ana dala girince GitHub videoyu kendisi yapar ve depo sahibine "Onayını bekliyor" başlıklı bir konu açar. Sahip `onay` yazarsa video yayın sırasına girer, `ret` yazarsa konu kapanır. Ücretli servis ve yapay zekâ anahtarı kullanılmaz.

| Yer | Ne işe yarar |
|---|---|
| `kanallar/<kanal>/kanal.yml`, `yazi/`, `figur/` | Kanalın sesi, renkleri, ezgisi, yazı tipleri, figürü. İkinci kanal yeni bir klasördür. |
| `kanallar/<kanal>/rehber/<yer>/bolum.yml` | Bölümün metni, altyazıları, zamanları, sesleri, özet kartı, başlığı ve açıklaması |
| `.../sayfalar.html`, `sahneler.js`, `img/` | O yere özel tasarlanan sayfalar, çizimler ve fotoğraflar |
| `uretim/` | Her bölümde ortak olan üretim: ses, müzik, kareler, kurgu, kontrol |

## Yeni rehber
1. `rehber/paris` klasörünü örnek al, yeni yerin klasörünü aç. Fotoğraf seçimi, çizimler ve ölçüler o yere özeldir, kopyalanmaz.
2. Her bilgiyi ve fotoğraf lisansını kontrol edip `kaynaklar.txt` dosyasına yaz. Haritada OpenStreetMap adı görünür kalmalı.
3. `python uretim/uret.py kanallar/aiona/rehber/<yer> --metin` metni ve okunuşları denetler. `--metin` olmadan videoyu yapar.
4. Değişiklik isteği aç. GitHub deneme videosunu yapar ama onaya göndermez. Sahip birleştirince asıl video üretilir.

Kurulum: `pip install -r uretim/requirements.txt`, `playwright install chromium-headless-shell`, `apt install ffmpeg fluidsynth musescore-general-soundfont`, `bash uretim/modeller.sh`.
