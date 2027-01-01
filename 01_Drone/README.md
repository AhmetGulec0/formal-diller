# 01 — Türkçe sesli komutla Drone MLM (20 puan)

## Ödevin amacı

Türkçe komutları bir niyet ve kontrollü parametre kümesine çeviren öğrenilmiş model, ses işleme seçenekleri ve güvenli komut geçitlerini bir araya getiren **eğitsel simülasyon prototipi**. Gerçek araçta kullanılmak üzere doğrulanmamıştır.

## Mimari

```mermaid
flowchart LR
    A["Metin veya WAV"] --> B["Whisper / NLU"]
    B --> C["Niyet ve parametre doğrulama"]
    C --> D["Güvenli sanal denetleyici"]
    D --> E["ArduPilot SITL"]
    A -.-> F["Doğrudan ses modeli: bağımsız deney"]
    F -.-> G["Deney ölçümleri; araç hareketine bağlı değil"]
```

## Hızlı başlatma

Python 3.10+ ve NumPy gereklidir. Kök dizinde `python -m pip install -r requirements.txt`; ardından aşağıdaki komutlar (ilk çalıştırma önceden eğitilmiş **Tiny NLU** ağırlığını kullanır). Gerçek ASR/SITL ayrı kurulum gerektirir; gerçek araca bağlanmayın.

```sh
cd 01_Drone
python demo.py
python demo.py --interactive
python -m unittest -v test_drone
# Yeniden eğitim istenirse:
python train.py
```

Model sıfırdan NumPy ile eğitilen tek başlı öz-dikkat, konumsal kodlama, artık bağlantılar, ileri besleme ve sınıflandırma katmanlarından oluşur. Bir metin sınıflandırma + kısıtlı slot çözümleyici yaklaşımıdır; serbest metin üreten Transformer değildir. 16 niyet, 5.464 parametre, 564 yapay eğitim cümlesi; şablonları ayrılmış 195 yapay test cümlesi, 194 tam eşleşme. Eksik/yanlış sayılar ve güvenli sözlük dışındaki ifadeler için ret mekanizması uygulanır. Bu ölçümün gerçek konuşmacı, gerçek mikrofon, gürültü veya uçuş başarısı anlamına gelmediğini özellikle belirtin. `test_predictions.csv` tüm sonuçlar, `demo_trace.json` sanal uçuşun adımlarıdır.

`voice.py` dışarıdan sağlanan yerel whisper.cpp çalıştırılabilir dosyası ve Türkçe destekli modelle 16 kHz, mono PCM WAV dosyasını işleme arayüzüdür. Örneğin:

```sh
python demo.py --wav komut.wav --whisper-exe /path/to/whisper-cli --whisper-model /path/to/ggml-tiny.bin
```

### İkinci doğrulama: gerçek ASR ve ArduPilot SITL

- Resmi çok dilli Whisper tiny, harici model ağırlığı ve yerel pywhispercpp motoruyla **12 yapay Türkçe ses kaydında** gerçekten çalıştırıldı: 3/12 tam JSON; bağımsız alan-sözlüğü prompt denemesi 4/12. İnsan konuşmacısı verisi değildir; WER yüksek ve ASR hedefi karşılanmadı.
- **Resmi ArduPilot Copter SITL testi PASS:** 8 MAVLink eylemi gerçek simülasyon telemetrisiyle doğrulandı. Yerel Whisper'dan gelen "Bekle." WAV komutu operatörün yazılı onayıyla LOITER'a dönüştürüldü. RTL sonunda araç indi ve disarm oldu. Fiziksel araca bağlanılmadı; hız komutu için yalnız ACK doğrulandı. `sitl_results.json`, `sitl_simulator.log`, önceki başarısız yapılandırma denemeleri ve tekrar çalıştırma rehberi kaynak kanıttır.
- **C alternatifi:** MFCC/log-mel temelli doğrudan ses sınıflandırıcısı 612 yapay sesle eğitildi. Ayrı 216 yapay ses testinde 100 tam komut (%46,30). Aynı 16 şablon-ayrık WAV'da Whisper+B 1/16, C 4/16; C 1 olumsuz girdiyi yanlış kabul etti. C, özgün önerideki dondurulmuş Whisper encoder değildir ve araç hareketine bağlanmaz.
- `README_ADDENDUM.md` gerçek ASR/SITL kurulum ve komutları; `C_README.md` doğrudan ses modelinin çalıştırılması. Resmi Whisper ağırlığı ve ArduPilot binary pakete gömülmemiştir, rehberde doğrulanabilir indirme kaynağı ve SHA-256 bulunur.
- İnsan kaydı için `voice_recording_plan.csv` ve `human_labels_example.csv` kullanılır. `prepare_voice_dataset.py labels.csv --output voice_manifests` en az üç anonim konuşmacıyla WAV doğrulamasını, konuşmacı bazında train/validation/test ayrımını ve aynı PCM kayıtlarının kümelere sızmasını engeller. Bu yalnız hazırlık aracıdır; **gerçek konuşmacı kaydı ve Whisper fine-tuning henüz yapılmadı**. Tam öneri 10–20 gönüllü ve 3–5 saat onamlı kayıt hedefler; veriler sağlanmadan insan sesi doğruluğu iddia edilmez.

### Üçüncü doğrulama: gerçek Türkçe insan sesi

Murat Kurtkaya'nın 2021 tarihli açık Turkish Speech Command Dataset (Kaggle, CC BY-NC-SA 4.0) kaynağından, 20 ayrı anonim konuşmacı etiketiyle önceden seçilen 20 izole sözcük (dur, iptal, ileri, geri, aç) üzerinde Whisper tiny + mevcut metin modeli çalıştırıldı. Tam JSON 14/20 (%70), **geçerli komut başarısı 2/8 (%25)**, ret 12/12, yanlış kabul 0/12; WER %60. Bu gerçek ses ölçümü yapay ses testinden ayrıdır. Ders için bizzat kaydedilen veri değildir; parametreli komutları ve uçuş güvenliğini kanıtlamaz. Ham üçüncü taraf WAV dosyaları pakete dahil değildir. `README_HUMAN_ASR.md` veri lisansı ve yöntem; `human_asr_results.json`, `human_command_manifest.json` ve `human_asr_test_output.txt` doğrulama kayıtlarıdır.

**Ek akustik eğitim:** Aynı açık Kaggle kaynağından önceki testle kaynak konuşmacı etiketi/WAV SHA-256/yol çakışması olmayan 50 yeni izole ses (5 sınıf × 10) ile MFCC/log-mel ve RBF kernel ridge keyword sınıflandırıcısı tek kez eğitildi. Önceki 20 bağımsız örnekte 18/20 tam JSON (%90), 6/8 geçerli komut (%75), 12/12 negatif ret ve 0/12 yanlış kabul; eşik öncesi doğru sınıf 14/20, medyan akustik özellik çıkarımı + sınıflandırma 0,781 ms. Kelime transkripsiyonu ve kapalı sınıf tahmini aynı görev değildir. Whisper tiny ile aynı testte %25 olan geçerli komut başarısı %75'e yükseldi. Bu, 5 kelimelik dar bir insan sesi sınıflandırmasıdır; tam parametreli komut veya Whisper fine-tuning değildir. Üçüncü taraf ham WAV ve model ağırlıkları pakete eklenmedi; kod, manifest ve ölçümler mevcuttur (`README_HUMAN_KEYWORD.md`, `human_keyword_results.json`). Model araç hareketlerine bağlanmadı.

**Sınırlama:** Gerçek SITL başarıyla çalışılmış, ayrıca açık veri setinden insan sesleri ölçülüp dar bir model eğitilmiş olsa da kapsamlı ASR hedefleri karşılanmadı. Kendi gönüllü kayıtları, tüm komut tiplerinde konuşmacı-ayrık deney ve Whisper fine-tuning yapılmadı. C güvenilir bir uçuş denetleyicisi değildir. Tüm kaynak çıktılar prototip/deney kanıtı olarak değerlendirilmelidir.

## Çalışma dosyaları ve doğrulama kanıtları

| İncelenecek öğe | Bağlantı |
|---|---|
| Metin modeli ve eğitim | [model.py](model.py), [train.py](train.py), [metrics.json](metrics.json), [test_predictions.csv](test_predictions.csv) |
| Sanal denetleyici ve senaryo | [drone.py](drone.py), [demo.py](demo.py), [demo_trace.json](demo_trace.json) |
| Ses işlem hattı | [voice.py](voice.py), [README_ADDENDUM.md](README_ADDENDUM.md), [asr_results.json](asr_results.json) |
| Resmi ArduPilot SITL | [sitl_run.py](sitl_run.py), [sitl_results.json](sitl_results.json), [sitl_simulator.log](sitl_simulator.log) |
| Model C sentetik ses deneyi | [C_README.md](C_README.md), [direct_audio.py](direct_audio.py), [direct_audio/](direct_audio/) |
| İnsan sesi Whisper deneyi | [README_HUMAN_ASR.md](README_HUMAN_ASR.md), [human_asr_results.json](human_asr_results.json) |
| İnsan sesi anahtar kelime deneyi | [README_HUMAN_KEYWORD.md](README_HUMAN_KEYWORD.md), [human_keyword_results.json](human_keyword_results.json) |
| Test kayıtları | [test_results.txt](test_results.txt), [C_test_results.txt](C_test_results.txt), [asr_pipeline_test_results.txt](asr_pipeline_test_results.txt), [voice_dataset_test_results.txt](voice_dataset_test_results.txt) |

## Paket-içi testler

Bu komutlar simülasyon/dosya tabanlı **21** test çalıştırır; yeniden ASR çıkarımı veya resmi SITL başlatmaz.

```sh
python -m unittest -v test_drone test_asr_pipeline test_voice_dataset
python direct_audio_test.py
```

Kaynaklar: Ders kapsamında verilen Türkçe Sesli Komutla Drone Kontrolü proje önerisi (orijinal belge yayımlanmamıştır); [ArduPilot Guided Mode](https://ardupilot.org/dev/docs/copter-commands-in-guided-mode.html); [Turkish speech command dataset](https://www.kaggle.com/datasets/muratkurtkaya/turkish-speech-command-dataset). [Lisans ve veri notları](../LICENSE_NOTICES.md).

