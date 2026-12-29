# Video üretimi

Yeni bölüm için değişiklik isteği açılınca GitHub videoyu kendisi yapar. Kontrollerden geçerse isteği de kendisi birleştirir. Kontrollerden geçen video kendiliğinden yayın sırasına girer ve `yayin.yml` sıradaki saatte yayınlar (Short her gün İstanbul saatiyle 22:17, uzun video Pazartesi İstanbul saatiyle 00:17), ayrıca onay istenmez. Geçemeyen video sıraya girmez, isteği açık kalır. Her yeni video yayından önce sırada en az 12 saat bekler (`en_erken`), sahip isterse durdurur. Ücretli servis ve yapay zekâ anahtarı kullanılmaz.

Sıraya giren her video için sahibe "Yayın sırasında" başlıklı bir sayfa (konu) açılır: video, tahmini yayın saati ve kontrol raporu oradadır. Sahip `dur` yazarsa video yayınlanmaz, `devam` yazarsa yeniden sıraya girer. Yalnızca sahibin kendi yazdığı yorum geçerlidir.

| Yer | Ne işe yarar |
|---|---|
| `kanallar/<kanal>/kanal.yml`, `yazi/`, `figur/` | Kanalın sesi, renkleri, ezgisi, yazı tipleri, figürü. İkinci kanal yeni bir klasördür. |
| `kanallar/<kanal>/rehber/<yer>/bolum.yml` | Bölümün metni, altyazıları, zamanları, sesleri, özet kartı, başlığı ve açıklaması |
| `.../sayfalar.html`, `sahneler.js`, `img/` | O yere özel tasarlanan sayfalar, çizimler ve fotoğraflar |
| `kanallar/<kanal>/kit/` | Hikâyelerin ortak 3D karakterleri, kapısı, dokuları ve çizim araçları |
| `uretim/` | Her bölümde ortak olan üretim: ses, müzik, kareler, kurgu, kontrol |

## Film: hikâyeler ve uzun uyku videoları
`bolum.yml` içinde `film: film.py` varsa bölüm kendi çizim programını getirir: `W`, `H`, `FPS` ve `frame(t)`. Çizim her karede yalnızca `t` değerine bağlı olmalı. Sıra şöyle:
1. `ses.komutlar` sesi ve altyazı zamanlarını üretir. Aynı anda `uc_boyut` listesindeki her Blender işi ayrı bilgisayarda çizilir (isteğe bağlı).
2. Film `parca` kadar işe bölünür, hepsi aynı anda çizilir.
3. Parçalar ve ses birleşir, kontroller yapılır.

Ses programı her cümlenin dosyasını ve metnini `lines/metin.json` içine yazar, GitHub cümleleri geri dinleyip denetler. Konuşma yoksa kısa videoda `anlatim: false` yazılır.

Süre `sure` ile yazılır ya da sesin ürettiği dosyadan okunur (`sure_dosya: tl2.json:END`). Programlar klasörleri ortamdan alır: `BOLUM_YOLU`, `SES_CIKTI`, `UC_CIKTI`, `KOKORO`.

- Uzun video örneği: `uzun/venedik`
- Hikâye örneği: `hikaye/paris-1909`. Karakterler, kapı sahnesi, dokular ve kartlar `kit/` içinde ortaktır. Yeni hikâyede metin, sahneler, fotoğraflar ve müzik o yere göre yeniden yazılır.
- `kuyrukta: true` olan bölüm sıraya elle eklenmiştir, ana dalda yeniden üretilmez.

## Yeni rehber
1. `rehber/paris` klasörünü örnek al, yeni yerin klasörünü aç. Fotoğraf seçimi, çizimler ve ölçüler o yere özeldir, kopyalanmaz.
2. Her bilgiyi ve fotoğraf lisansını kontrol edip `kaynaklar.txt` dosyasına yaz. Haritada OpenStreetMap adı görünür kalmalı.
3. `python uretim/uret.py kanallar/aiona/rehber/<yer> --metin` metni ve okunuşları denetler. `--metin` olmadan videoyu yapar.
4. Değişiklik isteği aç. Kontroller bozukluğu yakalar, zevki ve bilgi yanlışını yakalamaz. Bu yüzden videoyu önce kendin izlemek istiyorsan isteği **taslak** (draft) olarak aç: GitHub videoyu yapar ama birleştirmez. Hazır olunca "Ready for review" yap, video yeniden üretilir ve geçerse kendiliğinden sıraya girer.
5. Kendiliğinden birleşme yalnızca isteğin bütün dosyaları yeni bölüm klasörünün içindeyse olur. `uretim/`, `kit/`, saatler ya da var olan bir bölüm değişiyorsa istek sahibin birleştirmesini bekler. Ortak bir şey de değişecekse onu ayrı istekte gönder.

Kurulum: `pip install -r uretim/requirements.txt`, `playwright install chromium-headless-shell`, `apt install ffmpeg fluidsynth musescore-general-soundfont`, `bash uretim/modeller.sh`.

Dosyalar arası aktarımlar `tasi.sh` ile yapılır, takılırsa yeniden denenir. Ana dalda üretim yine de yarıda kalırsa sahibe "Video üretimi yarıda kaldı" konusu açılır.
