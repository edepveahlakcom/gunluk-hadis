#!/usr/bin/env python3
"""Bir kısa filmi Instagram'da Reels olarak paylaşır.

Kullanım: python reels.py filmler/01-bir-tabak-corba
Klasörde film.mp4, kapak.jpg ve aciklama.txt bulunur. Film dosyası doğrudan
yüklenir; kapak için KAPAK_URL (herkese açık adres) gerekir.
Ortam değişkenleri: IG_TOKEN, IG_USER_ID, KAPAK_URL, FILM_URL
"""
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

from gunluk import hesap, istek


def yukle(adres, token, film):
    boy = film.stat().st_size
    r = urllib.request.Request(adres, data=film.read_bytes(), method="POST", headers={
        "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(boy),
        "Content-Type": "application/octet-stream"})
    try:
        with urllib.request.urlopen(r, timeout=600) as y:
            return json.loads(y.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"Yükleme hatası {e.code}: {e.read().decode('utf-8', 'replace')[:500]}")


def bekle(api, kap, token):
    for _ in range(60):
        d = istek(f"{api}/{kap}?fields=status_code,status&access_token={token}")
        if d["status_code"] == "FINISHED":
            return
        if d["status_code"] in ("ERROR", "EXPIRED"):
            sys.exit(f"Instagram videoyu işleyemedi: {d}")
        time.sleep(10)
    sys.exit("Video zamanında işlenmedi, paylaşılmadı.")


def main(klasor):
    k = pathlib.Path(klasor)
    film, metin = k / "film.mp4", (k / "aciklama.txt").read_text("utf-8").strip()
    assert len(metin) <= 2200, "Açıklama 2200 karakteri geçiyor"
    token = os.environ["IG_TOKEN"].strip()
    api, uid, ad = hesap(token)
    ad = istek(f"{api}/{uid}?fields=username&access_token={token}").get("username")
    print("Hesap:", ad)
    if ad != "edepveahlakcom":
        sys.exit("Beklenen hesap @edepveahlakcom değil, durduruldu.")
    ortak = dict(media_type="REELS", caption=metin, cover_url=os.environ["KAPAK_URL"],
                 share_to_feed="true", is_ai_generated="true", access_token=token)
    kap = istek(f"{api}/{uid}/media", dict(ortak, upload_type="resumable"))
    adres = kap.get("uri") or f"https://rupload.facebook.com/ig-api-upload/v23.0/{kap['id']}"
    try:
        print("Yükleme:", yukle(adres, token, film))
        bekle(api, kap["id"], token)
    except SystemExit as e:
        print(e, "-> video adresinden deneniyor")
        kap = istek(f"{api}/{uid}/media", dict(ortak, video_url=os.environ["FILM_URL"]))
        bekle(api, kap["id"], token)
    son = istek(f"{api}/{uid}/media_publish", dict(creation_id=kap["id"], access_token=token))
    print("Paylaşıldı:", son["id"])
    print(istek(f"{api}/{son['id']}?fields=permalink,media_product_type,is_ai_generated&access_token={token}"))


if __name__ == "__main__":
    main(sys.argv[1])
