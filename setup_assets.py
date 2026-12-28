"""Shrift va emoji rasmlarini ochiq npm paketlaridan yuklab, assets/ papkasiga tayyorlaydi."""
import gzip, io, json, os, tarfile
import requests
from fontTools.ttLib import TTFont

A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


def pkg(url):
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    return tarfile.open(fileobj=io.BytesIO(r.content))


def main():
    os.makedirs(A, exist_ok=True)
    if not os.path.exists(f"{A}/emoji.json.gz"):
        t = pkg("https://registry.npmjs.org/@iconify-json/noto/-/noto-1.2.10.tgz")
        icons = json.load(t.extractfile("package/icons.json")); chars = json.load(t.extractfile("package/chars.json"))
        w, h, out = icons.get("width", 128), icons.get("height", 128), {}
        for code, name in chars.items():
            i = icons["icons"].get(name)
            if not i: continue
            e = "".join(chr(int(c, 16)) for c in code.split("-")).replace("\ufe0f", "")
            out[e] = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                      f'viewBox="0 0 {i.get("width", w)} {i.get("height", h)}">{i["body"]}</svg>')
        with gzip.open(f"{A}/emoji.json.gz", "wt", encoding="utf-8") as f: json.dump(out, f, ensure_ascii=False)
    if not os.path.exists(f"{A}/Baloo2.ttf"):
        t = pkg("https://registry.npmjs.org/@fontsource/baloo-2/-/baloo-2-6.0.1.tgz")
        font = TTFont(io.BytesIO(t.extractfile("package/files/baloo-2-latin-800-normal.woff2").read()))
        font.flavor = None
        font.save(f"{A}/Baloo2.ttf")


if __name__ == "__main__": main()
