# Sunshine — ikinci doğrulama (30 Aralık 2026)

**Web UI katkısı tamamlandı ve gerçek upstream web testleri ile üretim derlemesi geçti.** Native Sunshine host derlemesi, gerçek oyun akışı ve upstream PR kabulü bu kanıtların kapsamı değildir.

## Sonuçlar

| Kontrol | Sonuç |
| --- | --- |
| Yeni regresyon testi: değişiklikten önce | Beklendiği gibi FAIL; çok satırlı Warning kaydı aramada kayboluyor. |
| Yeni regresyon testi: değişiklikten sonra | PASS |
| Hedefli gerçek Vitest + Vue + jsdom | 18/18 (14 Vue bileşen testi + 4 saf JS testi) |
| Yeni log yardımcı fonksiyonu kapsamı | %100 statement, branch, function ve line |
| Tüm upstream web testleri | 17 dosya; **347/347 PASS** |
| Gerçek Vite üretim derlemesi | **PASS**, 2692 modül dönüştürüldü; Troubleshooting bundle üretildi |
| Üretim UI tarayıcı testi | **PASS**, Chromium: metin + log seviyesi, üç satırlı kayıt, tam panoya kopyalama, boş kesişim ve filtre temizleme |
| Mevcut master uyumluluğu | 0a176c26f918ef48864a47f11f546d15921cba3b: mevcut üç dosyada blob SHA değişmemiş, iki yeni dosya yok |
| Native host/gerçek API/oyun akışı | **BLOCKED** — resmi paket doğrulandı ve denendi, eksik dinamik kütüphane; ekran/capture/client yok |
| GitHub fork | **5/5 kaynak/test dosyası yayımlandı ve SHA ile doğrulandı** |
| GitHub upstream PR | **[Taslak PR #6450](https://github.com/SunshineStream/Sunshine/pull/6450) açıldı**, henüz birleştirilmedi |

Test/derleme, 30 Aralık 2026 tarihinde sabit upstream taban commit'i **cb33df7c0284853cf0746453b67dec1a01922236** üzerinde hazırlanan temiz, kısmi web çalışma ağacında koşuldu. GitHub bağlantısı ile upstream web kaynakları, public yerelleştirme/ikonlar, kök npm manifest ve lockfile, Vite/Vitest konfigürasyonları, tüm 16 orijinal web test dosyası ve bu testlerin gerektirdiği docs/native kaynak fixture dosyaları getirildi; Git blob SHA doğrulaması yapıldı. Yama uygulanmış beş dosya, önceki yama ile aynıdır. npm lockfile üzerinden 237 paket kuruldu. Tam upstream native depo derlenmedi; tüm web testleri ve gerçek UI build için gerekli kaynaklar yerelde bulunuyordu.

## Yeniden üretim

Kendi fork/checkout'unuzda doğru taban ve güncel Node.js sürümüyle:

```bash
git apply --check sunshine-log-filter.patch
git apply sunshine-log-filter.patch
npm ci --no-fund --no-audit
npx vitest run tests/web/log_entries.test.js tests/web/Troubleshooting.test.js --coverage --coverage.include=src_assets/common/assets/web/log_entries.js --maxWorkers=2
npm test -- --maxWorkers=2
npm run build
```

Tam web testleri gerçek `tests/web` dosyalarını kullanmıştır. Node.js v24.24.0; npm 11.21.3; Vitest 5.1.2; Vite 8.4.2. Derlemede CODECOV_TOKEN ve GITHUB_REPOSITORY dışarıya herhangi bir yayın yapılmaması için kaldırıldı. Sonuçlar `validation_logs/` altında: npm kurulum logu, önceki regresyon hata logu, hedefli test logu, tam test logu, JUnit raporu ve gerçek üretim derlemesi sonuç bölümü. İlk kontrollü tam test çağrısında kısmi checkout'ta iki testin istediği docs/native fixture eksikti; ilgili üç orijinal dosya getirildikten sonra aynı komutun **347/347 PASS** sonucu alınmıştır.

İsteğe bağlı gerçek tarayıcı tekrarı:

```bash
python3 -m pip install playwright
python3 browser_smoke.py --web-root /path/to/checkout/build/assets/web --chromium /path/to/chromium --screenshot sunshine-ui-warning-filter.png
```

`sunshine-ui-warning-filter.png` gerçek üretim Sunshine web bundle'ının Chromium'da çizilmiş görüntüsüdür. Yerel `127.0.0.1` sahte API fixture'ları kullanılır; gerçek host, UDP, ekran yakalama veya istemci ile bağlantı yapılmamıştır. Başarılı panoya kopyalama durumu yeşil onay ikonuyla görünür. Test çıktısı `chromium_smoke.log` dosyasındadır. Bu ortamda sistem Chromium sarmalayıcısı gerçek binary içermediği için geçici `@sparticuz/chromium@158.0.1` paketi kullanıldı; bu Sunshine bağımlılığı değildir ve pakete dahil edilmedi.

## PR hazır metni

`PR_TITLE.txt` ve `PULL_REQUEST_DRAFT.md`: LizardByte/.github upstream şablonuna uygun taslak, test sonuçları ve AI kullanımı işaretli. Fork üzerindeki kaynak aktarımı doğrulandı; bkz. `REMOTE_PUBLICATION.md`. Öğrencinin kişisel inceleme onayı sonrasında ana projede [taslak PR #6450](https://github.com/SunshineStream/Sunshine/pull/6450) açıldı ve AI katkı açıklaması ayrı yorum olarak da yayımlandı. Ekran görüntüsü PR'a yüklenmedi; paket içinde bulunmaktadır. PR kabulü ve uzak CI sonucu henüz doğrulanmamıştır.


## Native host / gerçek API / oyun akışı — ek ortam kabulü

- Resmi Sunshine stable release `v2026.914.233613` Debian 13 amd64 paketi (13.595.884 bayt), normal HTTPS doğrulamasıyla indirildi. GitHub Release'in ilan ettiği SHA-256 `a86f858cbae57f60ecebd445402ee0295c1c057b857bd45d44c2ea2d255cbbfb` ile eşleşti. Bu paket test edilen yamalı master kaynak sürümü değil, yalnızca native çalışma ortamını sınamak için kullanıldı.
- Paket scratch dizinine **kurulum yapmadan** açıldı. `ldd` yerel ortamda `libminiupnpc.so.18` eksik olduğunu gösterdi. Ağ yalıtımlı `sunshine --version` çalıştırması dinamik yükleyicide exit 127 ile durdu; host başlatılmadı. Eksik kütüphane için kurulum yapmayan tek bir `apt-get download libminiupnpc18` denemesi de paket bulunamadığı için exit 100 verdi.
- Sunshine, Moonlight ve Xvfb kurulu değil; DISPLAY/Wayland yok, /dev/dri, /dev/uinput, /dev/snd ve X11 soketi bulunmuyor. Bu nedenle native API ve gerçek oyun akışı **BLOCKED / çalışmadı**. Pahalı native derleme, sistem bağımlılığı kurulumu veya gerçek host, ağ ve oturum yapılandırması yapılmadı.
- `validation_logs/native_probe.log` gerçek uygunluk kontrolünün komut çıktılarını içerir. Önceki 347/347 web testleri, Vite üretim derlemesi ve gerçek Chromium + yerel sahte API testi geçerli; bunlar native/akış testi olarak sunulmaz.
