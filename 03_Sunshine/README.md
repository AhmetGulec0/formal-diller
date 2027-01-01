# 03 — Sunshine: log arama düzeltmesi ve filtre geliştirmesi (10 puan)

## Ödevin amacı

Açık kaynaklı Sunshine web arayüzünde arama sırasında çok satırlı hata ve uyarı kayıtlarının bütünlüğünü koruyan bir düzeltme yapmak; log seviyesine göre filtre eklemek ve değişikliği upstream testleriyle doğrulamak.

**Upstream katkı kaydı:** [Geliştirme dalı](https://github.com/AhmetGulec0/Sunshine/tree/fix/web-log-entry-filter) · [Taslak PR #6450](https://github.com/SunshineStream/Sunshine/pull/6450). PR kabul veya birleştirme garantisi değildir.

## Değişiklik

- **Önce:** Bir Warning kaydının ikinci satırı arandığında yalnız o satır gösterilebiliyor ve kayıt seviyesi kayboluyordu.
- **Sonra:** Önce tam log kaydı ayrıştırılır; metin ve seviye filtreleri tam kayıt üzerinde uygulanır. Kopyalama da eşleşen kayıtların tüm satırlarını korur.

![Değiştirilmiş Sunshine arayüzünün gerçek Chromium çıktısı](sunshine-ui-warning-filter.png)

*Görüntü: yerel API fixture ile gerçek Chromium üretim-web-bundle smoke testi; gerçek oyun akışı veya host API değildir.*

## Çalıştırma

Node.js 22+ (yerel paket testi) gereklidir. Tam upstream testlerinin tekrar üretim ayrıntıları [README_ADDENDUM.md](README_ADDENDUM.md) içindedir. Aşağıda ilk komut depo kökünden başlayan küçük yama testidir.

```sh
cd 03_Sunshine
node check_patch.mjs
```

Yama hedefi: https://github.com/SunshineStream/Sunshine
Temel commit: `cb33df7c0284853cf0746453b67dec1a01922236`

Önceki davranış: bir Warning kaydının ikinci satırını aramak, yalnız o satırı ve Info rengini gösteriyordu. Yeni davranış: önce tam kayıtları ayrıştırıp sonra metin/seviye ile filtreler; tarih, seviye ve bütün devam satırları korunur. Kopyalama da görünür tam kayıtları alır.

Kendi fork'undaki uygun tabanda, yamanın konumunu girerek:

```sh
git apply --check /path/to/sunshine-log-filter.patch
git apply /path/to/sunshine-log-filter.patch
npm ci
npx vitest run tests/web/log_entries.test.js tests/web/Troubleshooting.test.js
```

**İkinci doğrulama:** Upstream kilitli npm bağımlılıklarıyla gerçek 18/18 hedefli Vue/Vitest testi, 17 dosyadaki 347/347 tüm web testi, Vite üretim build ve gerçek Chromium üzerinden yerel API-fixture smoke testi geçti. Orijinal kodda regresyon testi beklenen şekilde FAIL. Görsel kanıt `sunshine-ui-warning-filter.png`, ayrıntılar `README_ADDENDUM.md` ve `validation_logs/` klasöründe. Güncel master SHA kontrol edildi; yama mevcut üç dosyadaki aynı blob SHA'ları ve iki yeni dosyanın yokluğu nedeniyle uyumlu.

**Native çalışma ortamı kontrolü:** Resmi Sunshine Debian 13 amd64 paketi (v2026.914.233613, değiştirilmiş kaynak değil) doğrulanıp kurulum yapılmadan çıkarıldı. İzole `--version` çağrısı `libminiupnpc.so.18` eksikliğinden 127 ile durdu; gerekli görüntü/yakalama aygıtları ve Moonlight istemcisi de yok. Native host/API ve gerçek oyun akışı **BLOCKED**; başarı iddia edilmiyor. Komut çıktıları `validation_logs/native_probe.log` dosyasında. Web değişikliği tam web testlerinden geçti.

**GitHub durumu:** [AhmetGulec0/Sunshine – fix/web-log-entry-filter](https://github.com/AhmetGulec0/Sunshine/tree/fix/web-log-entry-filter) dalında 5 commit ve 5 dosya yayımlandı; uzaktaki 5 Git blob SHA'sı test edilen yerel dosyalarla birebir eşleşti. [Ana proje ile karşılaştırma](https://github.com/SunshineStream/Sunshine/compare/master...AhmetGulec0:Sunshine:fix/web-log-entry-filter) birleştirme çakışması göstermiyor. Kişisel inceleme ve onay sonrasında [upstream taslak PR #6450](https://github.com/SunshineStream/Sunshine/pull/6450) 1 Ocak 2027 tarihinde açıldı. Durum: açık, taslak, birleştirilmemiş. AI katkısı açıklamada ve ayrı yorumda belirtilmiştir. `PULL_REQUEST_DRAFT.md` ve `REMOTE_PUBLICATION.md` ayrıntıları içerir. GPL-3.0-only upstream lisansı ve katkı kuralları geçerlidir.

## İncelenecek dosyalar

| Öğe | Kanıt |
|---|---|
| Değişikliği içeren tüm yama | [sunshine-log-filter.patch](sunshine-log-filter.patch) |
| Küçük paket-içi test | [check_patch.mjs](check_patch.mjs), [test_results.txt](test_results.txt) |
| Gerçek upstream testleri ve üretim build | [README_ADDENDUM.md](README_ADDENDUM.md), [validation_logs/](validation_logs/) |
| Gerçek Chromium smoke | [browser_smoke.py](browser_smoke.py), [chromium_smoke.log](chromium_smoke.log) |
| GitHub katkısı ve SHA doğrulama | [REMOTE_PUBLICATION.md](REMOTE_PUBLICATION.md), [INCELEME.md](INCELEME.md), [verification.txt](verification.txt) |
| PR açıklaması | [PULL_REQUEST_DRAFT.md](PULL_REQUEST_DRAFT.md) |

Bu ödev klasörü tüm Sunshine deposunun kopyası değil; uygulanan kaynak değişikliğini, test ve yayın kanıtlarını içeren ayrı bir katkı paketidir. Asıl değişiklikler yukarıdaki GitHub dalında kaynak dosya olarak incelenebilir. Sunshine GPL-3.0-only; [lisans metni](../licenses/GPL-3.0.txt) ve [lisans notları](../LICENSE_NOTICES.md).

