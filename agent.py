"""Kunlik agent.
  python agent.py make reel|post [--demo]   kontent yaratadi -> out/
  python agent.py publish                   out/ dagini Instagram'ga joylaydi
"""
import json, os, pathlib, sys, zlib
from datetime import datetime
from zoneinfo import ZoneInfo
import config

ROOT = pathlib.Path(__file__).parent
OUT, HIST = ROOT/"out", ROOT/"history.json"
history = json.loads(HIST.read_text("utf-8")) if HIST.exists() else []


def output(k, v):
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f: f.write(f"{k}={v}\n")


def make(kind, demo):
    now = datetime.now(ZoneInfo("Asia/Tashkent")); day = now.date().isoformat()
    if not demo and any(h["date"] == day and h["kind"] == kind for h in history):
        print("Bugun bu turdagi kontent allaqachon chiqqan."); output("made", "false"); return
    import render
    OUT.mkdir(exist_ok=True)
    if demo:
        data = json.loads((ROOT/"demo.json").read_text("utf-8"))[kind]
    else:
        import brain
        theme = (config.REEL_THEMES if kind == "reel" else config.POST_THEMES)[now.weekday()]
        data = brain.create(kind, theme, [h["title"] for h in history[-60:]])
    seed = zlib.crc32(data["title"].encode())
    if kind == "reel":
        import audio
        wav = str(OUT/"audio.wav")
        lengths = audio.build(data["scenes"], seed, wav, voiced="--no-voice" not in sys.argv)
        render.video(data, lengths, wav, str(OUT/"media.mp4")); os.remove(wav); name = "media.mp4"
    else:
        render.poster(data, str(OUT/"media.jpg"), seed, config.HANDLE); name = "media.jpg"
    tags = " ".join("#"+"".join(c for c in t if c.isalnum() or c == "_") for t in data["hashtags"])
    alt = data["title"] + (": " + ", ".join(i["text"] for i in data["items"]) if kind == "post" else "")
    (OUT/"meta.json").write_text(json.dumps({"kind": kind, "date": day, "file": name, "title": data["title"],
        "caption": f"{data['caption']}\n\n{tags}", "alt": alt, "data": data}, ensure_ascii=False, indent=1), "utf-8")
    print("Tayyor:", data["title"]); output("made", "true")


def publish():
    import instagram
    m = json.loads((OUT/"meta.json").read_text("utf-8"))
    repo, sha = os.environ["GITHUB_REPOSITORY"], os.environ["MEDIA_SHA"]
    urls = [f"https://raw.githubusercontent.com/{repo}/{sha}/{m['file']}", f"https://cdn.jsdelivr.net/gh/{repo}@{sha}/{m['file']}"]
    mid = instagram.publish(m["kind"], urls, m["caption"], m["alt"])
    history.append({"date": m["date"], "kind": m["kind"], "title": m["title"], "id": mid})
    HIST.write_text(json.dumps(history, ensure_ascii=False, indent=1), "utf-8")
    print("Instagram'ga joylandi:", mid)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["make"] and a[1:2] in (["reel"], ["post"]): make(a[1], "--demo" in a)
    elif a[:1] == ["publish"]: publish()
    else: sys.exit(__doc__)
