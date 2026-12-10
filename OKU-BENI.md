# Günlük hadis otomasyonu

Her gün 08:00'de (Türkiye saati) GitHub Actions:
1. `hadisler.json` listesindeki onaylı (`"onay": true`) bir sonraki hadisi seçer,
2. `sablon.html` ile 1080x1350 JPEG görsel üretir (`docs/gorseller/`),
3. `docs/bugun.json` dosyasını yazar (site hadis alanı bunu okur),
4. Görseli Instagram'ın resmi API'si ile paylaşır.

Gerekli GitHub gizli değeri: `IG_TOKEN` (Instagram uzun ömürlü erişim anahtarı).
Depo herkese açık olmalı (görsel adresini Instagram'ın okuyabilmesi için).

Elle deneme: Actions > Günlük hadis > Run workflow.
Önizleme: `python gunluk.py onizle 5`
Liste sona gelince başa döner. Yeni hadis eklemek için `hadisler.json`'a satır ekleyip `onay`'ı true yapın.
