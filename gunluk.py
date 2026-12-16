#!/usr/bin/env python3
"""Günlük hadis: sıradaki onaylı hadisi seçer, görseli üretir, siteye bilgi yazar,
Instagram'da paylaşır.

Kullanım:
  python gunluk.py hazirla        -> görsel + docs/bugun.json üretir (paylaşmaz)
  python gunluk.py paylas         -> docs/bugun.json'daki görseli Instagram'a gönderir
  python gunluk.py token-yenile   -> Instagram anahtarının süresini uzatır
  python gunluk.py onizle N       -> N. sıradaki hadisin görselini onizleme/ klasörüne üretir

Ortam değişkenleri (paylaşım için): IG_TOKEN, GORSEL_TABAN_URL
"""
import datetime as dt
import html
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.error
import urllib.request

KOK = pathlib.Path(__file__).resolve().parent
LISTE = KOK / "hadisler.json"
KAYIT = KOK / "docs" / "yayinlananlar.json"
BUGUN = KOK / "docs" / "bugun.json"
GORSELLER = KOK / "docs" / "gorseller"
TR = dt.timezone(dt.timedelta(hours=3))
IG = "https://graph.instagram.com/v23.0"
FB = "https://graph.facebook.com/v23.0"

ETIKETLER = "#hadis #hadisişerif #güzelahlak #ahlak #edep #edepveahlak #sünnet #peygamberimiz #islam #hikmet"


def oku(p, varsayilan):
    return json.loads(p.read_text("utf-8")) if p.exists() else varsayilan


def yaz(p, veri):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", "utf-8")


def kaynak_satiri(h):
    return f"{h['kaynak']} · {h['derece']}"


def chrome():
    for ad in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        if shutil.which(ad):
            return ad
    sys.exit("Chrome bulunamadı")


def gorsel_uret(h, hedef_jpg):
    from PIL import Image

    sablon = (KOK / "sablon.html").read_text("utf-8")
    sayfa = sablon.replace("{{METIN}}", html.escape(h["metin"])).replace(
        "{{KAYNAK}}", html.escape(kaynak_satiri(h)))
    gecici = KOK / "_render.html"
    gecici.write_text(sayfa, "utf-8")
    png = pathlib.Path(tempfile.mkdtemp()) / "g.png"
    try:
        subprocess.run([chrome(), "--headless=new", "--no-sandbox", "--disable-gpu",
                        "--hide-scrollbars", "--force-device-scale-factor=1",
                        "--window-size=1080,1350", "--virtual-time-budget=4000",
                        f"--screenshot={png}", gecici.as_uri()],
                       check=True, capture_output=True, timeout=120)
    finally:
        gecici.unlink(missing_ok=True)
    hedef_jpg.parent.mkdir(parents=True, exist_ok=True)
    Image.open(png).convert("RGB").save(hedef_jpg, "JPEG", quality=92)


def aciklama(h):
    return (f"“{h['metin']}”\n\n"
            f"Râvi: {h['ravi']}\n"
            f"📚 Kaynak: {h['kaynak']} ({h['derece']})\n\n"
            f"Her gün bir hadis-i şerif: edepveahlak.com\n\n{ETIKETLER}")


def siradaki():
    liste = [h for h in oku(LISTE, []) if h.get("onay")]
    if not liste:
        sys.exit("Onaylı hadis yok: hadisler.json içinde 'onay': true olan satır bulunmalı.")
    kayit = [k for k in oku(KAYIT, []) if k.get("paylasildi", True)]
    son = kayit[-1]["sira"] if kayit else 0
    sonraki = [h for h in liste if h["sira"] > son]
    return (sonraki or liste)[0]


def hazirla():
    bugun = dt.datetime.now(TR).date().isoformat()
    mevcut = oku(BUGUN, {})
    if mevcut.get("tarih") == bugun and mevcut.get("instagram"):
        print("Bugünün hadisi zaten paylaşıldı:", mevcut["sira"])
        return
    yaz(KAYIT, [k for k in oku(KAYIT, []) if k["tarih"] != bugun])
    h = siradaki()
    dosya = f"{bugun}.jpg"
    gorsel_uret(h, GORSELLER / dosya)
    veri = dict(tarih=bugun, sira=h["sira"], metin=h["metin"], ravi=h["ravi"],
                kaynak=h["kaynak"], derece=h["derece"], kaynak_link=h["kaynak_link"],
                gorsel=f"gorseller/{dosya}", aciklama=aciklama(h), instagram=None)
    yaz(BUGUN, veri)
    kayit = oku(KAYIT, [])
    kayit.append(dict(tarih=bugun, sira=h["sira"], paylasildi=False))
    yaz(KAYIT, kayit)
    print("Hazırlandı:", bugun, "sıra", h["sira"])


def istek(url, veri=None):
    govde = urllib.parse.urlencode(veri).encode() if veri else None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=govde), timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        adres = url.split("?")[0]
        sys.exit(f"API hatası {e.code} ({adres}): {e.read().decode('utf-8', 'replace')[:500]}")


def hesap(token):
    """Anahtar türüne göre API adresini ve Instagram hesap kimliğini bulur.
    'IG' ile başlayan anahtar: Instagram ile giriş (graph.instagram.com).
    Diğerleri (EAA...): Birleşik giriş / Facebook ile giriş (graph.facebook.com)."""
    if token.startswith("IG"):
        k = istek(f"{IG}/me?fields=user_id,username&access_token={token}")
        return IG, k["user_id"], k.get("username")
    taban = FB
    try:
        hesaplar = istek(f"{taban}/me/assigned_instagram_accounts?access_token={token}")["data"]
        if hesaplar:
            return taban, hesaplar[0]["id"], hesaplar[0].get("username")
    except SystemExit as e:
        print("assigned_instagram_accounts okunamadı:", e)
    if os.environ.get("IG_USER_ID", "").strip():
        return taban, os.environ["IG_USER_ID"].strip(), None
    sayfalar = istek(f"{taban}/me/accounts?fields=instagram_business_account{{id,username}}&access_token={token}")["data"]
    for s in sayfalar:
        if s.get("instagram_business_account"):
            return taban, s["instagram_business_account"]["id"], s["instagram_business_account"].get("username")
    sys.exit("Instagram hesabı bulunamadı; IG_USER_ID gizli değerini ekleyin.")


def paylas():
    token = os.environ["IG_TOKEN"].strip()
    taban = os.environ["GORSEL_TABAN_URL"].rstrip("/")
    veri = oku(BUGUN, {})
    if veri.get("instagram"):
        print("Bugün zaten paylaşıldı:", veri["instagram"])
        return
    api, uid, ad = hesap(token)
    resim = f"{taban}/{veri['gorsel']}"
    kap = istek(f"{api}/{uid}/media", dict(image_url=resim, caption=veri["aciklama"],
                                           access_token=token))["id"]
    for _ in range(30):
        durum = istek(f"{api}/{kap}?fields=status_code&access_token={token}")["status_code"]
        if durum == "FINISHED":
            break
        if durum == "ERROR":
            sys.exit("Instagram görseli işleyemedi")
        time.sleep(5)
    sonuc = istek(f"{api}/{uid}/media_publish", dict(creation_id=kap, access_token=token))
    veri["instagram"] = sonuc["id"]
    yaz(BUGUN, veri)
    kayit = oku(KAYIT, [])
    for k in kayit:
        if k["tarih"] == veri["tarih"]:
            k["paylasildi"] = True
    yaz(KAYIT, kayit)
    print("Paylaşıldı:", ad, sonuc["id"])


def kontrol():
    """Anahtarı dener, paylaşım yapmaz."""
    token = os.environ["IG_TOKEN"].strip()
    print("Anahtar türü:", token[:3] + "...", "uzunluk:", len(token))
    api, uid, _ = hesap(token)
    k = istek(f"{api}/{uid}?fields=username&access_token={token}")
    print("Anahtar çalışıyor. API:", api, "hesap: @" + k.get("username", "?"))
    try:
        lim = istek(f"{api}/{uid}/content_publishing_limit?fields=quota_usage,config&access_token={token}")
        print("Paylaşım hakkı:", lim.get("data"))
    except Exception as e:
        print("Paylaşım limiti okunamadı (izin eksik olabilir):", e)


def token_yenile():
    token = os.environ["IG_TOKEN"].strip()
    if not token.startswith("IG"):
        print("Bu anahtar türü bu yolla yenilenmez; süresi Meta panelinde görünür.")
        return
    r = istek(f"https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token={token}")
    gun = r.get("expires_in", 0) // 86400
    print(f"Anahtar yenilendi, {gun} gün geçerli.",
          "Anahtar metni aynı." if r.get("access_token") == token else
          "UYARI: anahtar metni değişti, GitHub'daki IG_TOKEN değerini güncelleyin.")


def onizle(sira):
    h = next(x for x in oku(LISTE, []) if x["sira"] == sira)
    hedef = KOK / "onizleme" / f"hadis-{sira:02d}.jpg"
    gorsel_uret(h, hedef)
    print(hedef)


if __name__ == "__main__":
    komut = sys.argv[1] if len(sys.argv) > 1 else "hazirla"
    {"hazirla": hazirla, "paylas": paylas, "token-yenile": token_yenile, "kontrol": kontrol}.get(
        komut, lambda: onizle(int(sys.argv[2])))()
