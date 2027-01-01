# 02 — Binate fonksiyonu, ZDD ve SAT ispatı (10 puan)

## Ödevin amacı

Boolean fonksiyonların binate/unate durumunu **semantik kofaktör tanıklarıyla** incelemek; klauz ailelerini ZDD kullanarak temsil etmek; değişken eleme stratejilerini karşılaştırmak ve UNSAT durumunda doğrulanabilir açık rezolüsyon ispatı üretmek.

## Yöntem

```mermaid
flowchart LR
  A["CNF formülü"] --> B["Kofaktör / binate analizi"]
  A --> C["ZDD: klauz aileleri"]
  B --> D["Eleme stratejisi"]
  C --> D
  D --> E{"SAT?"}
  E -->|Evet| F["Model"]
  E -->|Hayır| G["Açık rezolüsyon ispatı"]
  G --> H["Bağımsız ispat denetimi"]
```

## Çalıştırma

Python 3.10+ dışında paket gerekmez. Aşağıdaki komutları depo kökünden başlatın.

```sh
cd 02_Binate_ZDD
python demo.py
python -m unittest -v test_zdd_sat
```

Aynı değişkenin formülde hem pozitif hem negatif yazılması ile Boolean fonksiyonun semantik binate olması farklıdır. `binate_profiles.json` iki kofaktör arasındaki yükseliş/düşüş tanıklarını verir. ZDD'nin 0 ve 1 terminalleri, sıfır bastırmalı benzersiz düğüm tablosu ve özyinelemeli birleşim işlemi gerçek olarak uygulanır. DP değişken eleme, üç strateji ve iki literal sırası ile denenir; SAT için model, UNSAT için bağımsız doğrulanabilen açık rezolüsyon zinciri üretir. `example_unsat_proof.json` ve `benchmark.csv` kanıttır.

**Sınırlama:** Klauzlar elemede açılarak işleniyor; polinom boyutlu sıkıştırılmış LRAT/DRAT ispat sistemi veya endüstriyel SAT çözücü iddia edilmiyor. Binate_aware yaklaşımı küçük örneklerde min_product ile aynı sonucu verebilir; ölçümde ayrı bir üstünlük kanıtlanmadı. Semantik analiz üstel, küçük girişler içindir. Kaynak dosyadaki araştırma açığının tamamı çözülmedi.

## Doğrulama ve kanıtlar

- [zdd_sat.py](zdd_sat.py): ZDD çekirdeği, semantik analiz, SAT çözümleme ve ispat üretimi.
- [test_zdd_sat.py](test_zdd_sat.py): 6 otomatik test; rastgele CNF'lerde 100 formül × 6 strateji/sıra ayarı kaba kuvvet ile doğrulanır.
- [benchmark.csv](benchmark.csv): 36 küçük deney, strateji/sıra karşılaştırması.
- [binate_profiles.json](binate_profiles.json): XOR ve sentaktik işaretlerin semantik bağımsızlıkla farklı olduğu örnek tanıkları.
- [example_unsat_proof.json](example_unsat_proof.json): denetlenebilir örnek açık rezolüsyon ispatı.
- [demo_output.txt](demo_output.txt), [test_results.txt](test_results.txt): önceki doğrudan çalıştırma çıktıları.

Kaynak: Ders kapsamında sağlanan `zdd-sat-aciklar.md` araştırma açıkları özeti (orijinal belge yayımlanmamıştır). Uygulama, belirtilen araştırma sorularının eğitim ölçekli bir alt kümesine karşılık gelir.

