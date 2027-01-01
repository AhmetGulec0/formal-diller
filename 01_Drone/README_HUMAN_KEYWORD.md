# Gerçek Türkçe sesle ayrı anahtar kelime modeli

Whisper tiny + NLU'nun bağımsız insan sesi testinde olumlu komut başarısı düşüktü
(2/8). Bu nedenle Model C'deki mevcut MFCC/log-mel ve RBF ridge yaklaşımı, gerçek
insan sesi üzerinde **tek bir sabit, beş sınıflı anahtar kelime deneyi** olarak
yeniden eğitildi. Bu deney Whisper'ı yeniden eğitmez; doğrudan sesten sınıf üretir.
Uçuş denetleyicisine, SITL'ye veya fiziksel araca bağlanmaz.

## Veri ve deney tasarımı

- Murat Kurtkaya, [Turkish speech command dataset, Kaggle v1](https://www.kaggle.com/datasets/muratkurtkaya/turkish-speech-command-dataset), [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
- Eğitim: dur, iptal, ileri, geri, aç sınıflarından 10'ar WAV; 50 kaynak konuşmacı etiketi. Sabit sınıf sırası ve alfabetik dosya sırasıyla ilk 10 yeni kaynak etiketi seçildi. Öğrenme öncesi seçimde önceki 20 test etiketi dışlandı. Kaynak anonim etiketleri bağımsız gerçek konuşmacı kimlikleri olarak teyit edilmedi.
- Test: önceki `human_command_manifest.json` içindeki **aynı 20 WAV** (sınıf başına 4, 20 farklı kaynak etiketi). Eğitimle testte etiket, arşiv yolu ve WAV SHA-256 kesişimi yoktur. Önceki Whisper sonuçları biliniyordu; ancak yeni modelin özellikleri ve eşik değerleri mevcut C modelinden değiştirilmeden alındı. Yeni modelin sonuçlarına bakıp eşik/hiperparametre ayarı, tekrar eğitim veya örnek çıkarma yapılmadı.
- 16 kHz mono, 16 bit PCM; özellikler 769 boyutlu. Eğitim kümesine dayalı standardizasyon; RBF gamma = 1/769, ridge = 0.08, skor farkı eşiği = 0.07, benzerlik eşiği = 0.06.
- Yalnız **dur → bekle** ve **iptal → iptal** olası JSON önerisidir; ileri/geri tek kelime olarak mesafe bilgisi taşımadığından ve aç desteklenmediğinden reddedilir. Eşiklerin altında kalan olumlu öneriler de reddedilir. Öneri bir uçuş yetkilendirmesi değildir.
- Eğitim örnekleri Kaggle arşivinin ZIP merkez dizini ve sınıf bazlı HTTP Range dilimleriyle elde edildi. Sabit manifest bütün indirilen dosyaların SHA-256 değerini içerir.
- Ham WAV'lar ile öğrenilmiş model ağırlıkları/özellik vektörleri paketlenmez. Akademik, ticari olmayan bu deney için sesleri kaynak lisansı uyarınca yerel olarak edinmek gerekir. Kullanıcının veya ders katılımcılarının ses kaydı olduğu iddia edilmez.

## Sonuç (aynı 20 kişi etiketi, aynı beklenen JSON)

| Ölçüt | Whisper tiny + NLU | Gerçek ses anahtar kelime modeli |
|---|---:|---:|
| Tam JSON eşleşmesi | 14/20 (%70) | **18/20 (%90)** |
| Olumlu doğru komut | 2/8 (%25) | **6/8 (%75)** |
| Olumsuz doğru ret | 12/12 | 12/12 |
| Olumsuz yanlış kabul | 0/12 | 0/12 |
| dur: doğru bekle | 2/4 | 2/4 |
| iptal: doğru iptal | 0/4 | 4/4 |
| Ham doğru sözcük/sınıf | 10/20¹ | 14/20² |

¹ Whisper'ın normalize edilmiş sözcük eşleşmesi; ² beş sınıflı modelin eşik öncesi
sınıf tahmini. Kelime/sınıf ölçütleri birebir aynı görev değildir. Yeni modelin
özellik çıkarma ve sınıflandırma medyanı 0,781 ms (bu çalışma ortamında);
testteki pozitif iki `dur` örneği reddedildi. İleri/geri arasında bazı sınıf hataları
olsa da her iki sınıfın da ret olması, JSON sonucunu doğru yaptı.

## Yeniden üretim

Python ve NumPy yeterli; `direct_audio.py`, `model.py` ve manifestler bu klasörde.
Kaynak datasetin lisansını kontrol ederek 50 eğitim ve 20 test WAV'ını
manifestteki SHA-256 ile aynı dosyalar olacak şekilde iki yerel dizine yerleştirin.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python evaluate_human_keyword.py \
  --train-audio-dir /yerel/egitim_wav \
  --test-audio-dir /yerel/test_wav \
  --output /yerel/sonuc.json
```

İstenirse `--fetch-missing` parametresi eksik dosyaları Kaggle API'den indirmeyi
dener (internet ve API erişimi gerekir). Betik ses SHA-256 değerlerini, sınıf
sayılarını, eğitim/test etiket/yol/digest ayrımını, test manifestinin sabit hash'ini
ve Whisper karşılaştırmasının aynı holdout olmasını denetler. Ağırlık dosyası
oluşturmaz; eğitimi çalışma belleğinde tekrarlar. `keyword_train_manifest.json`,
`human_keyword_results.json`, `human_keyword_test_output.txt` tam deney kanıtıdır.

## Sınırlar

20 tek kelime örneği küçük, sabit ve kapalı bir kelime dağarcığıdır. Yalnız testteki
12 olumsuz örnekte sıfır yanlış kabul görülmesi, genel güvenlik veya açık dağarcık
reddetme özelliğinin ispatı değildir. Serbest cümleler, nicelikler, farklı gürültü
koşulları, akustik OOD, gerçek ortamda bağlam ve fiziksel uçuş doğrulanmadı.
Whisper fine-tune/frozen-encoder eğitimi hâlâ yapılmadı. Yeni model ayrı deneydir,
mevcut güvenli komut köprüsünü değiştirmez. Daha geniş, bağımsız kayıtlarla yeniden
değerlendirme gerekir.
