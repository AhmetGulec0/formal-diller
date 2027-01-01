# C — Doğrudan sesli komut sınıflandırıcısı (akustik temel model)

## Yapılan gerçek geliştirme

**WAV → log-mel/MFCC + zamansal havuzlama → öğrenilmiş RBF kernel ridge sınıflandırıcıları → niyet + sayısal slot → JSON komut önerisi.** Ara metin üretilmez, Whisper/ASR çağrısı yoktur. İki öğrenilmiş başlık 15.912 katsayı, 612 akustik destek örneği ve 769 boyutlu öznitelik kullanır. `direct_audio/model.npz` (~1,8 MB) ve `model.json` ile eğitim olmadan NumPy üzerinde çalışır.

Bu, öneri dosyasındaki **Whisper kodlayıcısı + küçük başlık** yaklaşımının birebir gerçekleştirilmesi değildir. Mevcut pywhispercpp Python arabirimi kodlayıcı çıktı tensörlerine erişim sağlamadığı için düşük maliyetli, doğrudan akustik sınıflandırma temeli oluşturuldu. Whisper tiny ağırlıkları yalnız A+B ASR karşılaştırmasında kullanıldı. C yalnız eSpeak-NG Türkçe yapay sesleri ile eğitildi, gerçek konuşmacı kaydı kullanılmadı.

## Tekrarlanabilir veri ayrımı

- 306 eğitim cümlesi × 2 hız/perde (138/44 ve 162/56) = **612 eğitim ses örneği**.
- 108 tamamen farklı metin × 2 görülmemiş hız/perde (148/62 ve 176/40) = **216 tutulmuş test ses örneği**.
- 104 eğitim, 40 test şablonu; eğitim/test arasında **0 ortak şablon, 0 ortak metin**. Sayı sözcükleri her niyetin izin verilen değerlerinden seçildi. Çelişkili birleşik ifadeler reddet etiketi ile test edildi.
- Sınıflandırıcı ve marj sınırları test sonuçlarından sonra ayarlanmadı. Eğitim WAV'ları dosyada saklanmadı: deterministik üretici ve eğitim manifesti bunları yeniden üretebilir.

## Sonuçlar

| Deney | A+B (gerçek Whisper tiny + B) | C (akustik doğrudan) |
| --- | ---: | ---: |
| 216 tutulmuş C test örneği | Çalıştırılmadı | **100/216 (%46,30)** tam JSON |
| Aynı 16 görülmemiş WAV, her niyetten deterministik 1 örnek | **1/16 (%6,25)** | **4/16 (%25,00)** |
| Aynı 16 WAV medyan işlem süresi (süreçler ayrı, model yüklendikten sonra) | 622,58 ms | 1,3112 ms |
| Aynı 16 WAV yanlış kabul (1 olumsuz) | 0/1 | 1/1 |
| 12 ortak smoke WAV | 3/12 | 12/12 (11 metin C eğitiminde vardı) |

216 örnek testinde ham niyet 109/216, olumsuz örnek ret 19/20 (yanlış kabul 1/20), medyan C işlem süresi 1,155 ms. A+B'nin aynı 16 WAV'da WER sonucu 1,0175 (%101,75; düzenleme eklemeleri nedeniyle %100'ü aşabilir); bütün komutları reddetti. C, görülmemiş phrasing ve çelişkili komutlarda başarısız olabilmektedir. **Bu sayılar gerçek insan konuşması performansı değildir, 16 örnek küçük ve yapaydır, doğrudan modelin güvenli veya üstün olduğunu kanıtlamaz.** C, yalnız komut önerir, hiçbir araç veya MAVLink bağlantısı açmaz. C'nin marjı olasılık/güven kalibrasyonu değildir. Gerçek sistemde insan verisi, aykırı komut testleri ve metin temelli B güvenlik denetimine eşdeğer güvenlik doğrulaması gereklidir; C tek başına hareket çalıştırmamalıdır.

## Kullanım

```sh
# Mevcut eğitilmiş model: NumPy dışında ses modeli bağımlılığı yok
python direct_audio.py direct_audio/comparison/heldout_01.wav
# Gerçek model ve tüm sonuç kanıtı için 7 test (NumPy yeterli)
OPENBLAS_NUM_THREADS=1 python direct_audio_test.py
# Eğitim/yeniden üretim: scipy, espeakng-loader gerektirir
OPENBLAS_NUM_THREADS=1 python direct_audio_train.py
# Aynı karşılaştırmayı yeniden çalıştır: pywhispercpp ve gerçek yerel model de gerekir
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python direct_audio_compare.py --whisper-model /path/to/ggml-tiny.bin
```

Windows için ortam değişkenleri PowerShell'de `$env:OPENBLAS_NUM_THREADS='1'` ve `$env:OMP_NUM_THREADS='1'` biçiminde ayarlanabilir; bunlar yalnız CPU iş parçacıklarını sınırlar. Hazır C modelini çalıştırmak için Whisper ağırlıklarını indirmek gerekmez. `generate_asr_samples.py` eSpeak-NG Türkçe sentetik ses üreticisi olarak A ile ortak kullanılır.

## Sonuç kanıtları

- `direct_audio/metrics.json`: model eğitimi, 216 örneğin ölçümü, smoke seti sonucu.
- `direct_audio/train_manifest.json`, `heldout_predictions.json`: ayrım ve ham tahmin kayıtları.
- `direct_audio/comparison/manifest.json`: A+B ve C'ye verilen **aynı 16 WAV** (ses dosyaları da klasörde).
- `direct_audio/comparison/asr_ab_results.json`, `direct_results.json`: ham sonuçlar; `comparison.json`: eşleştirilmiş sonuç tablosu ve süreler.
- `C_test_results.txt`: 7 regresyon testi çıktısı.

Whisper ile aynı donmuş kodlayıcı başlığının eğitimi, gerçek çok konuşmacılı ses veri kümesi, WER/komut başarısının insan sesinde karşılaştırılması ve gerçek donanım/SITL'e C ile kontrollü bağlanma halen gelecek işidir.
