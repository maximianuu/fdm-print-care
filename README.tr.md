# FDM Print Care

[English](README.md) · **Türkçe**

Yapay zekâ yardımcınızın 3D baskıyı hazırlamasını, denetlemesini ve izlemesini sağlayan bir [Agent Skill](https://agentskills.io/specification). Onaylamadığınız hiçbir şeyi yapmaz.

Düz Markdown ve küçük Python betiklerinden oluşur. Dosya okuyup Python çalıştırabilen her yardımcı kullanabilir, yalnız Claude değil. Talimatlar İngilizcedir; yardımcınızla Türkçe konuşabilirsiniz.

## Farkı ne?

- **Köşe kalkması tahmin edilmez, ölçülür.** İki yerel görme modeli, açıkça kalkmış bir köşeyi kaçırdı. `warp_gap.py` ilk katmanla parça arasında açılan koyu aralığı bulur.
- **Kamerasız başlayabilirsiniz.** `check.py` modele ya da dilimlenmiş dosyaya bakar, baskıya hazır olup olmadığını sade dille söyler.
- **Dilimlenen dosya geri okunur.** `verify_gcode.py` G-code'u istenen ayarlarla karşılaştırır.
- **İzlemeyi istediğiniz ajan yapar.** `watch.py` herhangi bir kamera komutu ve yapay zekâ modeliyle çalışır, Telegram'dan sorar, yanıt gelmezse bir şey yapmaz.
- **Onay kuralları skill'in parçasıdır.** Baskı onayınızla başlar, şüphede size sorulur, hiçbir baskı kendiliğinden iptal edilmez.

## Kurulum

`skills/fdm-print-care` klasörünü yardımcınızın skills klasörüne kopyalayın. Claude Code için bu klasör `~/.claude/skills/` ya da projenizdeki `.claude/skills/` klasörüdür. Başka bir yardımcı kullanıyorsanız ona `SKILL.md` dosyasını gösterin.

```bash
pip install -r requirements.txt
```

Sonra yardımcınıza şunları yazabilirsiniz:

- "Bu STL'yi TPU ile basmaya hazırla"
- "Kaç saat sürer, kaç gram gider?"
- "Köşesi kalktı, düzeltip yeniden hazırla"
- "Baskıyı izle, sorun görürsen bana sor"

## Kamerasız, iki dakikada başlayın

```bash
python skills/fdm-print-care/scripts/check.py parca.stl --material tpu --lang tr
python skills/fdm-print-care/scripts/check.py tabla.gcode.3mf --lang tr
```

```
OK  Süre: 5 sa 14 dk, filament: 60 g.
OK  Nozul 230, tabla 40 derece, malzeme TPU.
!!  Tabla 40 derece, TPU için alışılmadık (olağanı 45-62).

Basmadan önce bunlara bakın.
```

Bu, köşesi kalkan gerçek bir baskının dosyası. Aynı kılıfın 55 derecede ve köşe kulakçıklarıyla basılan öteki yarısı düzgün kaldı.

## Baskıyı izleme

```bash
export TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=...
python skills/fdm-print-care/scripts/watch.py \
  --frame-cmd "ffmpeg -y -i http://KAMERANIZ/stream -frames:v 1 {out}" \
  --filament 13,32,128 --telegram --lang tr
```

`--filament` takılı filamentin rengidir (R,G,B). Yalnız bu işe ayrılmış bir Telegram botu kullanın. Sorun görülürse fotoğraf gelir; "duraklat" ya da "devam etsin" yazarsınız. Yazıcınız bir komutla duraklatılabiliyorsa `--pause-cmd "..."` ekleyin; bu komut yalnız "duraklat" yanıtından sonra çalışır. `--lang tr` botun Türkçe yazmasını sağlar.

### Telegram kurulumu, beş adım

1. Telegram'da mavi tikli **@BotFather**'ı açın, `/newbot` yazın ve botunuza bir ad verin. Size bir anahtar (token) verir.
2. Terminalde: `export TELEGRAM_BOT_TOKEN='anahtarınız'`. Bu anahtar şifre gibidir, kimseyle paylaşmayın.
3. Yeni botunuzu açıp ona herhangi bir mesaj yazın. Siz yazmadan bot size yazamaz.
4. `python skills/fdm-print-care/scripts/watch.py --telegram-setup` komutu `TELEGRAM_CHAT_ID=...` satırını yazar. Onu da `export` ile tanımlayın.
5. İzleme komutunun sonuna `--test-message` ekleyip çalıştırın. Telegram'a kameradan bir kare gelmeli.

### Kamera komutu

`--frame-cmd`, bir kareyi `{out}` adresine kaydeden herhangi bir komuttur:

- Mac'te web kamerası: `ffmpeg -y -f avfoundation -framerate 30 -i 0 -frames:v 1 {out}`
- Linux'ta web kamerası: `ffmpeg -y -f v4l2 -i /dev/video0 -frames:v 1 {out}`
- Ağ kamerası ya da IP kamera uygulaması kurulu eski bir telefon: `ffmpeg -y -i http://ADRES/video -frames:v 1 {out}`
- Mac'te yazıcı programının kamera penceresi: `screencapture -x {out}` ve görüntünün yeri için `--crop x,y,genişlik,yükseklik`

Kamerayı parçanın ön köşesine, biraz yukarıdan bakacak şekilde sabitleyin.

## Sınırları

- `watch.py` sahte kamera ve sahte sohbetle sınandı. Dayandığı yöntem gerçek bir baskıda, yazarın kendi düzeninde çalıştı; bu betik henüz gerçek bir yazıcıyı duraklatmadı.
- 0,4 mm nozullu tek bir Bambu Lab P1P'de yapılan birkaç gerçek baskıya dayanır.
- `warp_gap.py` renkli, beyaz ve açık gri filamentte ölçer. Siyah ve koyu gride ölçemez, bunu açıkça söyler. Orta gri iyi ışık ister. Beyaz ve gri, gerçek mavi baskı karelerinin rengi değiştirilerek sınandı: kalkmış köşe 2/2, sağlam parçada yanlış alarm 0/21. Gerçek beyaz bir baskı henüz görmedi. P1P kamerasının açısına göre ayarlandı; başka açılarda bazı kalkmaları kaçırabilir. Gerçek bir kalkmış köşeye göre ayarlandı. Yaklaşık 2 mm'nin altındaki ya da kafanın arkasında kalan kalkmayı kaçırabilir. Gerçek bir baskıda, köşe inik dururken kenarın ortasında açılan küçük bir aralığı da kaçırdı.
- `pause_button.py` Bambu Studio'nun bugünkü ekranını %100 ölçekte tanır. Emin değilse sonuç vermez.
- Bambu Lab ile bağlantısı yoktur. Bu skill'e güvenip yazıcıyı başıboş bırakmayın.

## Sınamalar

```bash
python tests/test_all.py
```

## Lisans

MIT
