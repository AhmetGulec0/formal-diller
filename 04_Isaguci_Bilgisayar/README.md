# 04 — Îsâgûcî mantığı ve 8 bit sanal bilgisayar

## Ödevin amacı

Ebherî'nin Îsâgûcî mantığındaki beş tümel ve kategorik önerme fikrini modern Boolean/set semantiği ile ele alarak **kapılardan aritmetik, komut yürütme ve mantıksal çıkarıma** uzanan eğitsel bir 8 bit sanal bilgisayar prototipi oluşturmak.

## Mimari

```mermaid
flowchart LR
  A["Program / PC / IR"] --> B["Komut çözme"]
  B --> C["8 bit ALU"]
  B --> D["4 yazmaç ve 16 bayt RAM"]
  C --> E["Z / C bayrakları"]
  B --> F["Kategorik mantık yardımcı işlemcisi"]
  F --> G["Çıkarım veya karşı örnek"]
```

## Çalıştırma

Python 3.10+ ve standart kütüphane yeterlidir.

```sh
cd 04_Isaguci_Bilgisayar
python demo.py
python -m unittest -v test_logic_cpu
```

Sanal CPU: 4 adet 8-bit yazmaç, 16-byte RAM, komut sayacı, komut yazmacı, Z/C bayrakları ve mantık yardımcı işlemcisi. Temel kapılarla 8 bit ripple-carry toplama; AND/OR/XOR/NOT, LOAD/STORE, CMP ve dallanma komutları. Beş tümel modern bir tür tanımıyla temsil edilir; A/E/I/O kategorik önermelerinden sınırlı bir evrende kesin model-temelli sonuç/karşı örnek çıkarılır. Çelişkili bilgi tabanı ayrıca tanınır. `demo_trace.json` komut komut işlemci izidir.

**Sınırlama:** Fiziksel donanım değil, 8 bit eğitim emülatörü. Ebherî'nin mantığının modern set semantiğine uyarlanmış özgün bir tasarım. Boş terimlerin varlığı kabul edilir; klasik mantığın varoluş varsayımlarının tamamı aynen uygulanmaz. Terim sayısı en çok 12'dir.

## Doğrulama ve kanıtlar

- [logic_cpu.py](logic_cpu.py): temel mantık kapıları, ALU, bellek/yazmaçlar, komut yürütme, kategorik mantık ve beş tümel modeli.
- [demo.py](demo.py), [demo_output.txt](demo_output.txt), [demo_trace.json](demo_trace.json): örnek komut yürütme ve mantıksal sonuçlar.
- [test_logic_cpu.py](test_logic_cpu.py), [test_results.txt](test_results.txt): 8 otomatik test, 65.536 adet iki 8 bit sayının toplama kombinasyonu, tam toplayıcı, Barbara/Celarent çıkarımı, çelişki, bellek ve komut limitleri.
- Tarihsel kaynak: [TDV İslâm Ansiklopedisi — Îsâgûcî](https://islamansiklopedisi.org.tr/isaguci).

Bu çalışma bir donanım veya tarihsel metnin birebir uygulaması değildir; kaynak mantıktan esinlenmiş çağdaş, sınırlı bir yazılım modelidir.

