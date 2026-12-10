import os, json, urllib.request, urllib.error
t=os.environ["IG_TOKEN"].strip(); uid=os.environ.get("IG_USER_ID","").strip()
def g(u):
    try:
        with urllib.request.urlopen(u+("&" if "?" in u else "?")+"access_token="+t,timeout=30) as r: return r.read().decode()[:400]
    except urllib.error.HTTPError as e: return f"HATA {e.code}: "+e.read().decode()[:300]
for v in ("v23.0","v26.0"):
    b=f"https://graph.facebook.com/{v}"
    print(v,"me:",g(f"{b}/me?fields=id,name"))
    print(v,"assigned:",g(f"{b}/me/assigned_instagram_accounts"))
    print(v,"uid:",g(f"{b}/{uid}?fields=id,username"))
print("debug:",g(f"https://graph.facebook.com/v26.0/debug_token?input_token={t}"))
print("ig host:",g("https://graph.instagram.com/v23.0/me?fields=user_id,username"))
print("uid uzunluk", len(uid))
