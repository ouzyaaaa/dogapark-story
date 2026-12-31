"""Sıradaki story'yi Instagram'da paylaşır. Kullanım: paylas.py [deneme|paylas]"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TOKEN = os.environ.get("IG_TOKEN", "").strip()
PROXY = os.environ.get("IG_PROXY") == "1"  # anahtarı ağ geçidi ekler, burada görünmez
FACEBOOK = PROXY or TOKEN.startswith("EAA")  # EAA... Facebook, IG... Instagram girişiyle alınan anahtar
API = os.environ.get("IG_API") or ("https://graph.facebook.com" if FACEBOOK else "https://graph.instagram.com")
HESAP = os.environ.get("IG_HESAP", "").strip().lstrip("@").lower()  # birden çok hesap varsa hangisi
BEKLE = float(os.environ.get("BEKLE", "5"))
DURUM = Path("durum.json")


def istek(yontem, yol, **p):
    veri = urllib.parse.urlencode(p if PROXY else {**p, "access_token": TOKEN})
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


KIMLIK = os.environ.get("IG_KIMLIK", "").strip()  # Instagram hesap kodu; verilirse sayfa listesine bakılmaz


def hesap_bul():
    """(hesap kimliği, kullanıcı adı)"""
    if not FACEBOOK:
        ben = istek("GET", "me", fields="user_id,username")
        hesaplar = {ben["username"].lower(): ben["user_id"]}
    elif KIMLIK:
        x = istek("GET", KIMLIK, fields="id,username")
        hesaplar = {x["username"].lower(): x["id"]}
    else:
        alan = "instagram_business_account{id,username}"
        try:
            sayfalar = istek("GET", "me/accounts", fields=alan, limit=100)["data"]
        except RuntimeError as hata:
            try:
                sayfalar = [istek("GET", "me", fields=alan)]  # sayfa anahtarı
            except RuntimeError:
                raise hata from None
        ig = [x["instagram_business_account"] for x in sayfalar if "instagram_business_account" in x]
        hesaplar = {x["username"].lower(): x["id"] for x in ig}
    if HESAP:
        hesaplar = {k: v for k, v in hesaplar.items() if k == HESAP}
    if len(hesaplar) != 1:
        sys.exit("HATA: " + (f"birden çok Instagram hesabı var, IG_HESAP ile seçilmeli: {', '.join(hesaplar)}" if hesaplar
                 else "anahtarın eriştiği (Facebook Sayfası'na bağlı) Instagram hesabı bulunamadı"))
    ad, kimlik = next(iter(hesaplar.items()))
    return kimlik, ad


def sure_yaz():
    if not FACEBOOK or PROXY:
        return
    try:
        d = istek("GET", "debug_token", input_token=TOKEN)["data"]
    except Exception:
        return print("Anahtarın süresi okunamadı")
    b = d.get("expires_at", 0)
    print("Anahtar süresi:", "süresiz" if not b else f"{(b - time.time()) / 86400:.1f} gün kaldı")
    eksik = {"instagram_basic", "instagram_content_publish"} - set(d.get("scopes", []))
    if eksik:
        sys.exit(f"HATA: anahtarda eksik izin var: {', '.join(sorted(eksik))}")


def main(mod):
    if not TOKEN and not PROXY:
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
    kimlik, ad = hesap_bul()
    print(f"Hesap: @{ad} | sıradaki: {kalan[0]} | kalan: {len(kalan)}")
    if mod != "paylas":
        sure_yaz()
        return print("DENEME: bağlantı tamam, hiçbir şey paylaşılmadı")
    if bugun in durum["paylasilan"].values():
        return print("Bugünün story'si zaten paylaşılmış")
    kutu = istek("POST", f"{kimlik}/media", image_url=url, media_type="STORIES")["id"]
    bekle(kutu, ("FINISHED",))
    try:
        istek("POST", f"{kimlik}/media_publish", creation_id=kutu)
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
