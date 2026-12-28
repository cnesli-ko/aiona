# Video üretimi

Metni onaylanan bölüm ana dala girince GitHub videoyu kendisi yapar ve depo sahibine "Onayını bekliyor" başlıklı bir konu açar. Video taslak olarak durur, yalnızca sahip görür. Sahip `onay` yazarsa video yayın sırasına girer, `ret` yazarsa konu kapanır. Ücretli servis ve yapay zekâ anahtarı kullanılmaz.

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

Süre `sure` ile yazılır ya da sesin ürettiği dosyadan okunur (`sure_dosya: tl2.json:END`). Programlar klasörleri ortamdan alır: `BOLUM_YOLU`, `SES_CIKTI`, `UC_CIKTI`, `KOKORO`.

- Uzun video örneği: `uzun/venedik`
- Hikâye örneği: `hikaye/paris-1909`. Karakterler, kapı sahnesi, dokular ve kartlar `kit/` içinde ortaktır. Yeni hikâyede metin, sahneler, fotoğraflar ve müzik o yere göre yeniden yazılır.
- `kuyrukta: true` olan bölüm sıraya elle eklenmiştir, ana dalda yeniden üretilmez.

## Yeni rehber
1. `rehber/paris` klasörünü örnek al, yeni yerin klasörünü aç. Fotoğraf seçimi, çizimler ve ölçüler o yere özeldir, kopyalanmaz.
2. Her bilgiyi ve fotoğraf lisansını kontrol edip `kaynaklar.txt` dosyasına yaz. Haritada OpenStreetMap adı görünür kalmalı.
3. `python uretim/uret.py kanallar/aiona/rehber/<yer> --metin` metni ve okunuşları denetler. `--metin` olmadan videoyu yapar.
4. Değişiklik isteği aç. GitHub deneme videosunu yapar ama onaya göndermez. Sahip birleştirince asıl video üretilir.

Kurulum: `pip install -r uretim/requirements.txt`, `playwright install chromium-headless-shell`, `apt install ffmpeg fluidsynth musescore-general-soundfont`, `bash uretim/modeller.sh`.

Dosyalar arası aktarımlar `tasi.sh` ile yapılır, takılırsa yeniden denenir. Ana dalda üretim yine de yarıda kalırsa sahibe "Video üretimi yarıda kaldı" konusu açılır.
