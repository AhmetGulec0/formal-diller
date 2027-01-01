# Formal Diller ve Otomata Teorisi — Dört ödev

**Ahmet Güleç** · Ankara Üniversitesi · Yapay Zekâ ve Veri Mühendisliği · 2026–2027

Dört bağımsız çalışma: öğrenilmiş Türkçe drone komutlarının güvenli simülasyonu; binate fonksiyonlarının ZDD/SAT yaklaşımıyla incelenmesi; Sunshine açık kaynak katkısı; Îsâgûcî mantığından esinlenen 8 bit bilgisayar.

## Ödevler

Her proje ayrı klasörde **kaynak kod, çalıştırma açıklaması, testler ve deney kanıtları** ile yer alır.

| Ödev | Puan | Doğrulanan temel sonuç | Proje |
|---|---:|---|---|
| Drone MLM | 20 | 21 paket-içi test; gerçek ArduPilot SITL'de 8/8 MAVLink eylemi; dar insan sesi deneyinde 18/20 tam JSON | [01_Drone](01_Drone/) |
| Binate / ZDD | 10 | 6 otomatik test; 100 formül × 6 ayar; açık rezolüsyon ispatı | [02_Binate_ZDD](02_Binate_ZDD/) |
| Sunshine | 10 | 4 paket-içi test; yerelde 18/18 hedefli ve 347/347 upstream web testi; üretim build ve Chromium smoke | [03_Sunshine](03_Sunshine/) |
| Îsâgûcî bilgisayar | Belirtilmedi | 8 otomatik test; 65.536 adet 8 bit toplama çifti | [04_Isaguci_Bilgisayar](04_Isaguci_Bilgisayar/) |

## Hızlı çalıştırma

Gereksinimler: Python 3.10+, NumPy ve Node.js 22+. Depo kökünde:

```sh
python -m pip install -r requirements.txt
python run_all.py
```

Bütün yerel test ve üç çalıştırılabilir demo sırasıyla yürütülür: 35 Python testi ve 4 yerel Node.js testi. [Önceden kaydedilmiş test ve demo çıktıları](all_tests_and_demos.txt) incelemeye hazırdır. Bu hızlı komut gerçek ASR/SITL veya tam Sunshine upstream web doğrulamasını başlatmaz. Bunlar için ilgili proje README'leri ayrı adımlar verir.

## Rapor ve sunum

- [Dört ödevin yedi sayfalık doğrulama özeti (PDF)](Dort_Odev_Sunum_Ozeti.pdf)
- [11 slaytlık düzenlenebilir PowerPoint sunumu](Sunum/Formal_Diller_Dort_Odev_Sunumu.pptx) · [PDF sunum](Sunum/Formal_Diller_Dort_Odev_Sunumu.pdf)

## Sunshine katkısı

[Geliştirme dalı](https://github.com/AhmetGulec0/Sunshine/tree/fix/web-log-entry-filter) · [Taslak PR #6450](https://github.com/SunshineStream/Sunshine/pull/6450) · [Yayın ve test doğrulaması](03_Sunshine/REMOTE_PUBLICATION.md).

## Doğrulama sınırları

- **Drone:** fiziksel uçuş yoktur. Gerçek insan sesi verisi, beş izole sözcükten oluşan açık veri seti deneyidir; kapsamlı konuşma tanıma, kendi gönüllü kayıtları veya Whisper fine-tuning değildir. Doğrudan ses deneyleri araç denetleyicisine bağlı değildir.
- **Binate/ZDD:** küçük ölçekli eğitim prototipi; üretilen ispat açık rezolüsyondur, sıkıştırılmış LRAT/DRAT veya endüstriyel çözücü değildir.
- **Sunshine:** web düzeltmesi ve yerel upstream web testleri doğrulandı; native host ve gerçek oyun akışı ortam yetersizliği nedeniyle doğrulanmadı. PR taslaktır; upstream kabulü veya birleştirilmesi iddia edilmiyor.
- **Îsâgûcî:** fiziksel bilgisayar değil, 8 bit yazılım emülatörüdür ve modern küme semantiğine dayalı sınırlı eğitim modelidir.

## Kaynaklar ve lisans

Ders sırasında verilen iki özgün referans dokümanının yeniden yayımlanma izni doğrulanmadığı için bu açık depoda orijinalleri bulunmaz. İlgili proje README'lerinde kaynak atıfları korunmuştur. Üçüncü taraf yazılım, açık veri lisansı ve kullanım sınırları: [LICENSE_NOTICES.md](LICENSE_NOTICES.md), [GPL-3.0 lisans metni](licenses/GPL-3.0.txt).
