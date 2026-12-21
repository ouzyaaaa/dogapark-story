# Günlük story

`storyler/` klasöründeki sıradaki görseli her gün 19.07'de Instagram'da story olarak paylaşır.

- **Aç / kapat:** Settings → Secrets and variables → Actions → Variables → `OTOMATIK` = `acik` (kapatmak için sil)
- **Gizli anahtarlar:** `IG_TOKEN` (Instagram), `YENILEME_PAT` (anahtarı yenilemek için)
- **Dene:** Actions → Günlük story → Run workflow → `deneme`
- **Bir story'yi iptal et:** `storyler/` içinden sil
- **Saat:** `.github/workflows/story.yml` içindeki `cron` (UTC, Türkiye saatinden 3 saat geri)
