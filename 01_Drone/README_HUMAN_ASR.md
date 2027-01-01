# Gerçek Türkçe insan sesi — bağımsız komut testi

## Kaynak ve lisans

**Murat Kurtkaya, Turkish speech command dataset** (Kaggle, 2021, veri seti versiyon 1). Kaynak: https://www.kaggle.com/datasets/muratkurtkaya/turkish-speech-command-dataset . Kaggle'ın resmî, erişilebilir veri seti listeleme API'si kaynağın `CC BY-NC-SA 4.0` lisansını, 2021-03-11 tarihini ve 550.556.984 byte sıkıştırılmış boyutunu doğruladı (https://www.kaggle.com/api/v1/datasets/list?search=turkish%20speech%20command%20dataset). Lisans: https://creativecommons.org/licenses/by-nc-sa/4.0/.

Bu kaynaktaki gerçek insan sesi olarak yayımlanmış izole komut WAV'ları (16 kHz, mono, 16 bit, 1 s) yalnızca ders amaçlı, ticari olmayan bağımsız test için kullanıldı. **Ham sesler ZIP'e eklenmedi, model bu seslerle eğitilmedi veya fine-tune edilmedi.** Bunların ders kapsamında öğrencilerce kaydedildiği iddia edilmez. Kaynakta bulunan anonim konuşmacı etiketleriyle kimlik belirleme yapılmadı.

## Önceden belirlenen test seçimi

Yüksek maliyetli 550 MB arşiv indirilmedi: ZIP son 64 KiB ve 2.690 MB merkezi dizin bilgileri Range GET ile okundu, ardından gereken 20 adet 32.044 byte WAV tek tek indirildi. Önce **dosya adı sıralı ilk dört farklı, önceki seçilmiş etiketlerle çakışmayan konuşmacı** örneği alındı; sabit kategori sırası *dur, iptal, ileri, geri, aç*. Toplam 20 örnekte 20 farklı anonim kaynak konuşmacı etiketi bulunuyor. Seçim ASR çıkarımından önce yapıldı ve 20/20 örnek erişildi. Her WAV'ın SHA-256 değeri ve özgün kaynak yolu `human_command_manifest.json` içinde tutulur.

- 4 **dur** → bekle, 4 **iptal** → iptal: 8 pozitif örnek.
- 4 **ileri**, 4 **geri**: tek sözcük, zorunlu mesafe bilgisi eksik, ret.
- 4 **aç**: sistemin izinli uçuş komutları dışında, ret.
- Diğer aday: [MLCommons Multilingual Spoken Words Corpus](https://huggingface.co/datasets/MLCommons/ml_spoken_words), CC BY 4.0; TR test shard'ı erişilebilir ve SHA-256 `9580812b60cb0f34942126988425c3ec78a3f9bfe33614100eb5826f80c870ce` doğrulandı. Ancak bu test shard'ı yalnız bir iptal ve sıfır dur/bekle örneği içerdiği için dengeli komut testi için kullanılmadı. Bu kaynak değerlendirme sonuçlarına karıştırılmadı.

## Sonuç (mevcut pretrained Whisper tiny + mevcut metin modeli)

| Ölçüt | Gerçek insan izole komut testi |
|---|---:|
| Hazırlanan / kullanılan WAV | 20 / 20 |
| Tam JSON eşleşmesi | 14/20 = %70 |
| Pozitif komutların doğru anlaşılması | 2/8 = %25 |
| Negatiflerin reddi | 12/12 |
| Negatif yanlış kabul | 0/12 |
| Gerçek doğru transkript | 10/20 |
| WER | %60 |
| Medyan CPU ASR gecikmesi | 472,91 ms |

Whisper, 4 'dur' kaydının 2'sini doğru çözüp bekle komutuna dönüştürdü; 4 'iptal' kaydını doğru çözemedi (NLU reddetti). Dolayısıyla **%70 toplam doğruluk, pozitif komut tanıma başarısı olarak sunulmamalıdır**: %25 pozitif komut başarısı gerçek operasyon için yetersizdir. Negatif ret testinin küçük örneklemde tamamı geçildi; kapsamlı güvenlik garantisi vermez. Bu bağımsız test yalnız izole sözcükler içindir; 'iki metre ileri git' gibi tam parametreli komutları, gerçek uçuşu veya kendi toplanan insan sesi veri setini temsil etmez. Whisper fine-tune yapılmamıştır; bu deney mevcut sentetik testleri ve SITL doğrulamasını değiştirmez.

`human_asr_results.json` ham transkript ve JSON tahminlerini, gecikmeleri, etiketleri ve hata bilgilerini; `human_asr_test_output.txt` gerçek çalıştırma çıktısını içerir.

## Tekrar çalıştırma

Mevcut `requirements_optional.txt` ile aynı Whisper modeli, `ggml-tiny.bin` SHA-256 `be07e048e1e599ad46341c8d2a135645097a538221678b7acdd1b1919c6e1b21`. Yalnızca açıkça izin verildiğinde 20 kaynak sesi tek tek indirilir. Dosyalar model/ZIP dışında, eğitim amaçlı yerel bir klasörde tutulmalıdır:

```bash
python evaluate_human_asr.py --whisper-model local_models/ggml-tiny.bin --audio-dir /tmp/human_command_wavs --fetch-missing
```

Veri daha önce indirilmişse `--fetch-missing` olmadan aynı komut çevrimdışı çalışır. Her dosya için manifest SHA-256 kontrolü zorunludur. Bu test ayrı, isteğe bağlı bir dış veri değerlendirmesidir; standart testler ağ veya insan sesi indirimi yapmaz. Veri setinin CC BY-NC-SA 4.0 lisans koşulları geçerlidir.
