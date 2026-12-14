# Hesap dosyaları

17 Kasım 2026 4. kontrolün hesapları. Python 3 ile bu klasörün içinde çalışır.

- `model.py`: gövde ve parçaların 3B yerleşimi (mm, gram). `layout("son")` son hal; "eski" ve "yeni" karşılaştırma için.
- `analiz.py`: eski ve küçük gövdeyi karşılaştırır. Ağırlık merkezi, atalet, servo hız-kuvvet modeliyle yatma simülasyonu, akım, ısı, pin ve kablo boyları.
- `analiz2.py`: son yerleşimin tam kontrolü. Fişlerle çakışma, yürüme payları, devrilme, kayma, kenar sensörü, akım ve pil süresi, ısı, kablo boyları. Sonucu `analiz_son.json`'a, yerleşimi `yerlesim.json`'a yazar.
- `prototip_uret.py` + `prototip_sablon.html` → eski (kutu modelli) prototip sayfası, 5. sürüm. 19 Kasım'dan beri prototip sayfası `..\govde\prototip_cad.py` ile çizilen gerçek parçalardan üretiliyor.
- `robot-baglanti-plani.html`: bağlantı planı sayfasının kaynağı (12. sürüm, `plan_guncelle.py` ile basılacak gövdeye göre güncellendi; önceki hali `robot-baglanti-plani_v11.html`).

Yeniden çalıştırmak için:

```bash
python -X utf8 analiz2.py
```

```bash
python -X utf8 prototip_uret.py
```

Parçalar gelince ölçülen değerler (ağırlıklar, servo kuvveti, ölçüler) `model.py` ve `analiz.py` içindeki `SERVO` sözlüğüne yazılıp hesaplar tekrar çalıştırılır.
