# Drone — Gerçek çevrimdışı ASR ve ArduPilot SITL ek doğrulaması

## Tamamlanan yeni işler

- Resmî, çok dilli **Whisper tiny** 74 MiB ön-eğitimli modeli gerçek CPU çıkarımıyla çalıştırıldı (pywhispercpp 1.5.3). WAV format kontrolü, düşük güven ve güvenli sözlük retleri, yazılı onay kapısı korunuyor.
- **12 adet Türkçe sentetik eSpeak-NG (0.2.4) WAV** oluşturuldu. Bunlar insan sesi değildir. `asr_samples/manifest.json` komutları, etiketleri, süreyi ve sentez koşullarını içerir. `generate_asr_samples.py` corpus'u yeniden üretebilir.
- Aynı 12 WAV'a iki konfigürasyon uygulandı; referans cümleler ayrı tutuldu. Whisper'a ilk çalışmada prompt verilmedi. Tek iyileştirme denemesinde tüm corpus'a aynı genel Türkçe uçuş alanı terimleri verildi (tek tek test komutları verilmedi). Her iki sonuç dosyada saklandı.

| ASR deneyi | Tam JSON | WER | CER | Medyan ASR | Negatif yanlış kabul |
|---|---:|---:|---:|---:|---:|
| Whisper tiny, promptsuz | 3/12 (%25,00) | %65,63 | %33,75 | 489,99 ms | 0/2 |
| Whisper tiny, genel alan promptu | 4/12 (%33,33) | %65,63 | %36,25 | 729,14 ms | 0/2 |

`asr_results.json`, `asr_domain_prompt_results.json` ve ilgili çıktı dosyaları ham tahminleri içerir. Bu zayıf sonuçlar gizlenmemiştir. Sentetik ses üzerinde 12 örnek, gerçek insan konuşması doğruluğunun veya güvenliğinin kanıtı değildir. Ön-eğitimli Whisper gerçekten çalıştırıldı; **Whisper tiny ince ayarı / ses tanıma A modeli eğitimi yapılmadı**, çünkü onamlı Türkçe insan ses kaydı yoktur. Çevrimdışılık, paketler ve model dosyaları önceden yerel olarak hazırlanması koşuluyla sağlanır.

## Gerçek SITL kabulü — PASS

Resmî **ArduCopter V4.7.3** Linux x86-64 SITL çalıştırılabilir dosyası (git-version: d9c5097c3d8333435712ffed86bca8ce00c4bb46) yerel bir alt işlem olarak başlatıldı. Script yalnız kendi açtığı geçici TCP bağlantısına, loopback 127.0.0.1 üzerinden bağlanır. Sadece sabit SHA-256 ile doğrulanan gerçek simülatör binary'sini kabul eder. Dış IP, seri port, gerçek araç veya donanım bağlantısı kullanılmadı.

Pilot adımıyla GUIDED modu ve arming checks sağlık kontrolü doğrulandıktan sonra sesli komutun değil yer istasyonunun verdiği manuel arm uygulandı. Önceki üç kurulum denemesinde arming reddi/quad parametresi/ivmeölçer kalibrasyonu engelleri gözlendi. ArduPilot'un resmî autotest stok sanal araç parametreleri kullanılarak çözüldü; **ARMING_CHECK devre dışı bırakılmadı, zorla arm yapılmadı**. Önceki başarısız sonuçlar ayrı JSON olarak korunur.

11 metin/ses/manuel onay girdisi ile 8 gerçek MAVLink eylemi, simülatör telemetrisiyle kontrol edildi:

| Eylem | Gerçek SITL sonucu |
|---|---|
| 3 m kalkış | ACK 0, ilk toleranslı yükseklik 2,436 m |
| 2 m ileri | NED hedefi, 0,756 m konum hatası |
| 3 m sol | NED hedefi, 0,756 m konum hatası |
| +1 m irtifa | NED hedefi, 0,759 m konum hatası |
| 90° sağa dönüş | ACK 0, ilk toleranslı dönüş 84,91° |
| Hız 1 m/s | ACK 0; hover sırasında gerçekleşen hız ölçülmedi |
| Bekle | `sample_08.wav` → gerçek Whisper çıktısı `Bekle.` → yazılı onay → ACK 0 ve gerçek LOITER modu |
| Eve dön | ACK 0, RTL, iniş ve otomatik disarm; −0,004 m yükseklik ve eve yatay 0,028 m hata |

Konum kabul toleransı 0,8 m; kalkış 0,6 m ve yaw 8° toleransındadır. Alınan değerler ilk kabul toleransına giren ölçümlerdir; sürekli kararlı uçuş doğruluğunu ölçen geniş test sonucu değildir. Hız adımında yalnız komut kabulü doğrulandı. Sesli LOITER, benchmark corpus'undaki başarılı bir örnekle yapılan entegrasyon gösterimidir; tüm corpus'un başarısı gibi sunulmaz. `sitl_results.json` (PASS), `sitl_test_output.txt`, `sitl_simulator.log` ve telemetri izleri kanıttır.

## Yeniden üretim

Model ve SITL binary'si büyüklük/lisans/sürüm nedeniyle ZIP içinde değildir. Linux/WSL x86-64 üzerinde, mevcut Drone klasöründen ayrı bir sanal ortam kurun:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install numpy -r requirements_optional.txt
mkdir -p local_models
curl -fL -o local_models/ggml-tiny.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.bin
curl -fL -o local_models/arducopter https://firmware.ardupilot.org/Copter/stable-4.7.3/SITL_x86_64_linux_gnu/arducopter
sha256sum local_models/ggml-tiny.bin local_models/arducopter
chmod +x local_models/arducopter
```

Beklenen SHA-256 değerleri (doğrulanmadığında devam etmeyin; `stable` ileride değişebilir):

- `ggml-tiny.bin`: `be07e048e1e599ad46341c8d2a135645097a538221678b7acdd1b1919c6e1b21`
- `arducopter`: `37e8502e9dd7ed19f4e825c37e2992f4128d41f1cc92837c1dc07a172b62cb1e`
- Bundled resmî stock `sitl_stock_copter.parm`: `5e01345b45d1c6190b28bece5638bbdd4cf1cce35e05bbbf480ab24d2b51aa0e` — upstream ArduPilot, GPL-3.0 kaynaklı autotest quad params: https://raw.githubusercontent.com/ArduPilot/ardupilot/d9c5097c3d8333435712ffed86bca8ce00c4bb46/Tools/autotest/default_params/copter.parm

```bash
# Paket içindeki WAV corpus'unu tekrar oluşturmak isteğe bağlıdır:
python generate_asr_samples.py
# Gerçek CPU ASR değerlendirmeleri:
python evaluate_asr.py --whisper-model local_models/ggml-tiny.bin
python evaluate_asr.py --whisper-model local_models/ggml-tiny.bin --domain-prompt --output asr_domain_prompt_results.json
# Gerçek local SITL entegrasyon testi (başlamadan başka bir SITL kapalı olmalıdır):
python sitl_run.py --arducopter local_models/arducopter --whisper-model local_models/ggml-tiny.bin
# Basit WAV → NLU demonstrasyonu (gerçek uçuş bağlantısı yok; varsayılan sanal durum yerde):
python demo.py --wav asr_samples/sample_08.wav --whisper-model local_models/ggml-tiny.bin
```

SITL başlatma parametreleri script tarafından yönetilir: `-w --model quad --speedup 4 --home 41.000000,32.000000,10,0 --defaults sitl_stock_copter.parm --serial0 tcp:<boş-port>:wait`. Yeni geçici çalışma dizini ve EEPROM kullanılır. Simülasyon koordinatları test verisidir; gerçek uçuş komutu olarak kullanılamaz. Bağlantı veya hedef doğrulaması başarısız olursa ilerlemez ve kendi simülatör sürecini kapatır.

Dört standart yeni regresyon testi optional bağımlılıklar olmadan çalışır: `python -m unittest -v test_asr_pipeline`. İleri ASR/SITL değerlendirmeleri açıkça isteğe bağlı komutlardır; standart test çalıştırıcısı bunları yeniden indirip çalıştırmaz.

## Kaynaklar

- Whisper tiny GGML çok dilli model: https://huggingface.co/ggerganov/whisper.cpp
- ArduPilot SITL resmî firmware sürüm dizini: https://firmware.ardupilot.org/Copter/stable/SITL_x86_64_linux_gnu/
- ArduPilot Guided mod MAVLink komutları: https://ardupilot.org/dev/docs/copter-commands-in-guided-mode.html
- ArduPilot autotest defaults: https://github.com/ArduPilot/ardupilot/blob/d9c5097c3d8333435712ffed86bca8ce00c4bb46/Tools/autotest/default_params/copter.parm
