# FDM Print Care

[English](README.md) · **Türkçe**

Yapay zekâ yardımcınızın 3D baskıyı hazırlamasını, denetlemesini ve izlemesini sağlayan bir [Agent Skill](https://agentskills.io/specification). Onaylamadığınız hiçbir şeyi yapmaz.

Düz Markdown ve küçük Python betiklerinden oluşur. Dosya okuyup Python çalıştırabilen her yardımcı kullanabilir, yalnız Claude değil. Talimatlar İngilizcedir; yardımcınızla Türkçe konuşabilirsiniz.

## Farkı ne?

- **Köşe kalkması tahmin edilmez, ölçülür.** İki yerel görme modeli, açıkça kalkmış bir köşeyi kaçırdı. `warp_gap.py` ilk katmanla parça arasında açılan koyu aralığı bulur.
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

## Baskıyı izleme

```bash
export TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=...
python skills/fdm-print-care/scripts/watch.py \
  --frame-cmd "ffmpeg -y -i http://KAMERANIZ/stream -frames:v 1 {out}" \
  --filament 13,32,128 --telegram
```

`--filament` takılı filamentin rengidir (R,G,B). Yalnız bu işe ayrılmış bir Telegram botu kullanın. Sorun görülürse fotoğraf gelir; "duraklat" ya da "devam etsin" yazarsınız. Yazıcınız bir komutla duraklatılabiliyorsa `--pause-cmd "..."` ekleyin; bu komut yalnız "duraklat" yanıtından sonra çalışır. Botun mesajları şimdilik İngilizcedir.

## Sınırları

- `watch.py` sahte kamera ve sahte sohbetle sınandı. Dayandığı yöntem gerçek bir baskıda, yazarın kendi düzeninde çalıştı; bu betik henüz gerçek bir yazıcıyı duraklatmadı.
- 0,4 mm nozullu tek bir Bambu Lab P1P'de yapılan birkaç gerçek baskıya dayanır.
- `warp_gap.py` renkli filament ister; beyaz, gri ve siyahta ölçemez. Gerçek bir kalkmış köşeye göre ayarlandı. Yaklaşık 2 mm'nin altındaki ya da kafanın arkasında kalan kalkmayı kaçırabilir. Gerçek bir baskıda, köşe inik dururken kenarın ortasında açılan küçük bir aralığı da kaçırdı.
- `pause_button.py` Bambu Studio'nun bugünkü ekranını %100 ölçekte tanır. Emin değilse sonuç vermez.
- Bambu Lab ile bağlantısı yoktur. Bu skill'e güvenip yazıcıyı başıboş bırakmayın.

## Sınamalar

```bash
python tests/test_all.py
```

## Lisans

MIT
