# Formal Diller ve Otomata Teorisi — Ödevler

Ankara Üniversitesi · Yapay Zeka ve Veri Mühendisliği · Ahmet Güleç · 2026–2027

Dört çalışmanın kaynak kodu, doğrulanmış test çıktıları, model dosyaları ve raporları [Formal_Diller_Odevleri.zip](Formal_Diller_Odevleri.zip) içinde bulunur. [7 sayfalık sunum özeti](Dort_Odev_Sunum_Ozeti.pdf).

| Ödev | Puan | Durum |
|---|---:|---|
| Drone MLM | 20 | Türkçe sesli komut prototipi, ArduPilot SITL: 8/8 |
| Sunshine | 10 | Bug fix + seviye filtresi, 347/347 web testi |
| Binate / ZDD | 10 | Binate analizi, ZDD ve SAT çözümü, rezolüsyon ispatı |
| Îsâgûcî | Belirtilmedi | 8 bit sanal bilgisayar ve kategorik mantık birimi |

**Sunshine:** [fork geliştirme dalı](https://github.com/AhmetGulec0/Sunshine/tree/fix/web-log-entry-filter) · [upstream taslak PR #6450](https://github.com/SunshineStream/Sunshine/pull/6450). PR henüz birleştirilmedi; gerçek native host ve yayın testi doğrulanmadı.

## Çalıştırma

ZIP dosyasını indirin, açın ve `Dort_Odev_Paketi` klasöründe:

```sh
python -m pip install -r requirements.txt
python run_all.py
```

Tek tek ödevleri kendi klasörlerinden çalıştırmak için ZIP içindeki README rehberine bakın. Drone için fiziksel uçuş ve Whisper fine-tuning tamamlanmamıştır; gerçek insan sesiyle beş sınıflı ayrı deney ve SITL simülasyonu sonuçları pakette açıklanmıştır.

ZIP SHA-256: `b9bf09bbae939d881fbfc3f392f2052781824a9af70b9acac3663bc17f0a822a`

Ders kaynaklarının orijinalleri yeniden paylaşım izni doğrulanmadığından GitHub kopyasına eklenmemiştir; kullanıcıya teslim edilen asıl ZIP'te korunur. Üçüncü taraf lisans ve atıfları: [LICENSE_NOTICES.md](LICENSE_NOTICES.md) ve arşiv içindeki lisans metni.
