"""Sıradaki story'yi Instagram'da paylaşır. Kullanım: paylas.py [deneme|paylas]"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

API = os.environ.get("IG_API", "https://graph.instagram.com")
TOKEN = os.environ.get("IG_TOKEN", "").strip()
BEKLE = float(os.environ.get("BEKLE", "5"))
DURUM = Path("durum.json")


def istek(yontem, yol, **p):
    veri = urllib.parse.urlencode({**p, "access_token": TOKEN})
    url = f"{API}/{yol}"
    r = urllib.request.Request(url if yontem == "POST" else f"{url}?{veri}",
                               data=veri.encode() if yontem == "POST" else None, method=yontem)
    try:
        with urllib.request.urlopen(r, timeout=60) as c:
            return json.load(c)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Instagram {e.code}: {e.read().decode(errors='replace')[:500]}") from None


def bekle(kutu, hedef):
    for _ in range(24):
        d = istek("GET", kutu, fields="status_code,status")
        if d["status_code"] in hedef:
            return
        if d["status_code"] in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Görsel işlenemedi: {d}")
        time.sleep(BEKLE)
    raise RuntimeError("Instagram zamanında yanıt vermedi")


def main(mod):
    if not TOKEN:
        sys.exit("HATA: IG_TOKEN gizli anahtarı girilmemiş")
    durum = json.loads(DURUM.read_text())
    bugun = datetime.now(ZoneInfo("Europe/Istanbul")).date().isoformat()
    kalan = [f.name for f in sorted(Path("storyler").glob("*.jpg")) if f.name not in durum["paylasilan"]]
    if not kalan:
        sys.exit("Story'ler bitti, yenileri eklenmeli")
    url = f"{os.environ['GORSEL_ADRESI']}/storyler/{kalan[0]}"
    with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as c:
        if c.headers.get_content_type() != "image/jpeg":
            sys.exit(f"HATA: görsel açılmıyor: {url}")
    ben = istek("GET", "me", fields="user_id,username")
    print(f"Hesap: @{ben['username']} | sıradaki: {kalan[0]} | kalan: {len(kalan)}")
    if mod != "paylas":
        return print("DENEME: bağlantı tamam, hiçbir şey paylaşılmadı")
    if bugun in durum["paylasilan"].values():
        return print("Bugünün story'si zaten paylaşılmış")
    kutu = istek("POST", f"{ben['user_id']}/media", image_url=url, media_type="STORIES")["id"]
    bekle(kutu, ("FINISHED",))
    try:
        istek("POST", f"{ben['user_id']}/media_publish", creation_id=kutu)
    except Exception as e:  # yanıt kaybolduysa çift paylaşma: gerçekten çıktı mı diye bak
        print("Yayın yanıtı alınamadı, kontrol ediliyor:", e)
        if istek("GET", kutu, fields="status_code")["status_code"] != "PUBLISHED":
            raise
    durum["paylasilan"][kalan[0]] = bugun
    DURUM.write_text(json.dumps(durum, indent=1) + "\n")
    print(f"PAYLAŞILDI: {kalan[0]}")
    if len(kalan) <= 10:
        print(f"::warning::Sadece {len(kalan) - 1} story kaldı")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "deneme")
