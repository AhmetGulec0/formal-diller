# GitHub yayını ve doğrulama — 1 Ocak 2027

- **Fork:** https://github.com/AhmetGulec0/Sunshine
- **Yayımlanan geliştirme dalı:** https://github.com/AhmetGulec0/Sunshine/tree/fix/web-log-entry-filter
- **Dalın uç commit'i:** `71da38a7e7dbd9e98409e4750e09f1671036e8e8`
- **Fork tabanı:** `0a176c26f918ef48864a47f11f546d15921cba3b`
- **Upstream master (kontrol anı):** `2154659d54ff1ae3a5c12e7e0b9bab53403d9601`
- **Upstream farkı:** https://github.com/SunshineStream/Sunshine/compare/master...AhmetGulec0:Sunshine:fix/web-log-entry-filter
- **Fark:** 5 commit, yalnızca 5 dosya, +161/-72 satır. Upstream, fork tabanından 3 commit ileride; GitHub karşılaştırma ekranı “Able to merge” gösterdi.
- **Doğrulama:** GitHub'dan okunan tüm yayımlanan Git blob SHA'ları test edilen yerel dosyalarla birebir eşleşti. Mevcut 3 dosyanın upstream başlangıç SHA'ları güncel master'da değişmemiş, 2 yeni dosya da mevcut değil.

| Yayımlanan dosya | Doğrulanmış Git blob SHA |
|---|---|
| `src_assets/common/assets/web/Troubleshooting.vue` | `ee0e49d8cc38c0252497e3e98d8b4ae1e4eb9620` |
| `src_assets/common/assets/web/log_entries.js` | `ea324dbac9b1d3b56467c201b93dd330b54ab552` |
| `src_assets/common/assets/web/public/assets/locale/en.json` | `418290943bf9020c5158989a91cbd6aaf875667d` |
| `tests/web/Troubleshooting.test.js` | `bf58b5695f178552c8de8462204d2c4989acf3b0` |
| `tests/web/log_entries.test.js` | `083c8273d870c9bfc5dc0f1807911f6d133f6df1` |

## Test ve PR durumu

- Yerel upstream web testleri **347/347 PASS**, hedefli testler **18/18 PASS**, Vite üretim build ve mock API kullanan Chromium smoke **PASS**.
- Test edilen sabit upstream commit'i `cb33df7c0284853cf0746453b67dec1a01922236`; yayımlanan 5 dosya aynı. Güncel master üzerinde testler yeniden koşulmuş değildir; uzak CI sonucu iddia edilmez.
- Native host / gerçek oyun akışı **BLOCKED**; resmi Debian paketinin izole probe çalışması eksik bağımlılık nedeniyle başlatılamadı.
- Upstream taslak PR **[#6450](https://github.com/SunshineStream/Sunshine/pull/6450) yayımlandı**. Katkıcı kişisel incelemesini tamamladığını doğrulayıp gönderimi onayladı. 1 Ocak 2027, 17:32 (Türkiye saati); API doğrulaması: açık, taslak, birleştirilmemiş, birleştirme çakışması yok, 5 commit, 5 dosya, +161/-72.
- AI katkısı hem açıklamada hem [ayrı yorumda](https://github.com/SunshineStream/Sunshine/pull/6450#issuecomment-8283265366) belirtildi. PR açıklamasında yerel testler ve doğrulama sınırları açıklandı. Ekran görüntüsü pakette, PR üzerinde ekli değil.
- Gönderilmiş PR metni, başlık ve inceleme rehberi bu klasördedir; API doğrulama özeti `validation_logs/github_pr_6450.json` dosyasında. Upstream kabulü veya birleştirme iddiası yoktur. Katkı politikası: https://docs.lizardbyte.dev/latest/developers/contributing.html#ai-usage
