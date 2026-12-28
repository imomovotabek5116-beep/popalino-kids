"""Metaning rasmiy Instagram API'si (Instagram Login) orqali joylash."""
import os, time
import requests
import config


class IGError(RuntimeError): pass


def _call(method, path, **params):
    r = requests.request(method, f"{config.GRAPH}/{path}", timeout=60,
                         headers={"Authorization": f"Bearer {os.environ['IG_TOKEN']}"},
                         **({"params": params} if method == "GET" else {"data": params}))
    if not r.ok:
        raise IGError(f"Instagram {path} -> {r.status_code}: {r.text[:600]}")
    return r.json()


def _container(kind, url, caption, alt):
    p = {"caption": caption, "is_ai_generated": "true"}
    p.update({"media_type": "REELS", "video_url": url} if kind == "reel" else {"image_url": url, "alt_text": alt})
    cid = _call("POST", f"{os.environ['IG_USER_ID']}/media", **p)["id"]
    for _ in range(20):
        st = _call("GET", cid, fields="status_code,status")
        if st["status_code"] == "FINISHED": return cid
        if st["status_code"] in ("ERROR", "EXPIRED"): raise IGError(f"Media qabul qilinmadi: {st}")
        time.sleep(15)
    raise IGError("Instagram mediani 5 daqiqada tayyorlab ulgurmadi")


def publish(kind, urls, caption, alt):
    """Havolalarni navbat bilan sinaydi. Yakuniy publish faqat bir marta chaqiriladi, shunda post ikki marta chiqmaydi."""
    err = None
    for url in urls:
        try:
            cid = _container(kind, url, caption, alt)
            break
        except IGError as e:
            print("Havola ishlamadi:", e); err = e
    else:
        raise err
    return _call("POST", f"{os.environ['IG_USER_ID']}/media_publish", creation_id=cid)["id"]
