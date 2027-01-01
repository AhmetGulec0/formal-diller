# Upstream PR öncesi inceleme (öğrenci için)

Kaynak farkı: `sunshine-log-filter.patch` (5 dosya; +161 / -72 satır). Açıklamalar aşağıdaki değişiklikleri izlemek içindir; katkı politikasına göre kodu ve testleri bizzat incelemek, anlamak ve iddiaları doğrulamak gerekir.

| Dosya | İncelenecek işlev |
|---|---|
| `src_assets/common/assets/web/log_entries.js` | Zaman damgası ile başlayan kayıtları ayrıştırma, devam satırını birleştirme, seviye tanıma; Critical → Error. `filterLogEntries` metin ve seviyeyi AND ile uygular. |
| `src_assets/common/assets/web/Troubleshooting.vue` | Önce ayrıştırma, sonra filtre; seviye seçicisi, tam kayıt kopyalama ve filtre değişiminde gezinme sıfırlama. |
| `src_assets/common/assets/web/public/assets/locale/en.json` | Filtre etiketleri ve seviyeler. |
| `tests/web/Troubleshooting.test.js` | Aramada eşleşen devam satırının tarih, Warning ve diğer devam metinleri ile birlikte kalmasını test eder. |
| `tests/web/log_entries.test.js` | Ayrıştırma, metin/seviye ortak filtresi, sıranın korunması, bilinen/ bilinmeyen seviye davranışı. |

Önceki hatayı açıklayabil: Bir Warning kaydının ikinci satırını aradığımızda eski uygulama satırları önce filtreliyor ve zaman damgasını kaybediyor. Sonra ayrıştırma, çıplak satırı Info kabul ediyor. Yeni yöntem aynı kayıt nesnesini, zaman damgası ve tüm devam satırları ile koruyor.

Doğrulanmış testler: eski regresyon FAIL, yeni regresyon PASS; 18/18 hedefli, 347/347 tüm web testleri, Vite build ve sahte yerel API'li gerçek Chromium testi PASS. Native host ve oyun akışı başarıyla çalıştırılmadı. Yapılmayan testler için başarı iddia etme.

Upstream katkı kuralları: https://docs.lizardbyte.dev/latest/developers/contributing.html#ai-usage
PR taslağında AI katkısı belirtilmiştir. Öğrenci kişisel inceleme ve gönderim onayını verdikten sonra 1 Ocak 2027 tarihinde [taslak PR #6450](https://github.com/SunshineStream/Sunshine/pull/6450) açılmıştır; kabul edilmiş veya birleştirilmiş değildir.
