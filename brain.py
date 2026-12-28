"""AI qismi: kunlik g'oya va matn yozadi, so'ng bolalar uchun xavfsizligini tekshiradi."""
import json
import anthropic
import config
from render import has_emoji

S, I = {"type": "string"}, {"type": "integer"}


def _obj(**p):
    return {"type": "object", "properties": p, "required": list(p), "additionalProperties": False}


REEL = _obj(title=S, caption=S, hashtags={"type": "array", "items": S},
            scenes={"type": "array", "items": _obj(emoji=S, count=I, text=S, say=S)})
POST = _obj(title=S, caption=S, hashtags={"type": "array", "items": S},
            items={"type": "array", "items": _obj(emoji=S, text=S)})
VERDICT = _obj(ok={"type": "boolean"}, reason=S)

RULES = f"""Sen {config.AGE} yoshli bolalar uchun ta'limiy kontent yozadigan tajribali pedagogsan.
Kanal nomi: {config.BRAND}. Barcha matnlar tili: {config.LANGUAGE}. Sodda, iliq, grammatik jihatdan to'g'ri va qisqa gaplar yoz.
Qoidalar:
- Faktlar aniq va tekshirilgan bo'lsin. Ishonching komil bo'lmasa, boshqa fakt tanla.
- Qo'rqinchli, zo'ravon, diniy, siyosiy, reklama yoki tibbiy mazmun bo'lmasin.
- Xavfli harakatga (olov, tok, dori, balandlik, suv, notanish odam) undama.
- Mavjud multfilm qahramonlari, brendlar, qo'shiq va she'rlardan foydalanma. Hammasi original bo'lsin.
- Bolalardan ism, manzil, rasm yoki izoh yozishni so'rama.
- caption ota-onalarga qaratilgan bo'lsin: bola bilan birga nima qilish mumkinligini ayt."""


def _ask(system, prompt, schema):
    client = anthropic.Anthropic(max_retries=4, timeout=180)
    r = client.messages.create(
        model=config.MODEL, max_tokens=8000, system=system,
        messages=[{"role": "user", "content": prompt}],
        output_config={"format": {"type": "json_schema", "schema": schema}})
    if r.stop_reason != "end_turn":
        raise ValueError(f"AI javobi to'liq emas: {r.stop_reason}")
    return json.loads("".join(b.text for b in r.content if b.type == "text"))


def problems(kind, d):
    """Kod bilan tekshiriladigan talablar. Bo'sh ro'yxat = hammasi joyida."""
    e = []
    if not 3 <= len(d["title"]) <= 32: e.append("title 3-32 belgi bo'lsin")
    if len(d["caption"]) > 1500: e.append("caption 1500 belgidan oshmasin")
    if not 3 <= len(d["hashtags"]) <= 5: e.append("hashtags 3-5 ta bo'lsin")
    rows = d["scenes"] if kind == "reel" else d["items"]
    lo, hi = (5, 8) if kind == "reel" else (4, 4)
    if not lo <= len(rows) <= hi: e.append(f"qatorlar soni {lo}-{hi} bo'lsin")
    for n, r in enumerate(rows, 1):
        if not has_emoji(r["emoji"]): e.append(f"{n}: emoji aynan bitta standart emoji bo'lsin")
        if not 1 <= len(r["text"]) <= (42 if kind == "reel" else 26): e.append(f"{n}: text juda uzun")
        if kind == "reel":
            if not 1 <= r["count"] <= 6: e.append(f"{n}: count 1-6 bo'lsin")
            if not 1 <= len(r["say"]) <= 160: e.append(f"{n}: say 160 belgidan oshmasin")
    return e


def create(kind, theme, recent):
    if kind == "reel":
        task = """30-45 soniyalik video ssenariysi yoz: 5-8 sahna. Birinchi sahna qiziqtiruvchi savol, oxirgisi iliq xulosa.
Har sahnada: emoji - bitta standart emoji (asosiy rasm); count - u ekranda necha marta chiqadi (sanash bo'lmasa 1, eng ko'pi 6);
text - ekrandagi yozuv, 42 belgigacha, emojisiz; say - ovoz o'qiydigan matn, 160 belgigacha, raqamlar so'z bilan, emojisiz.
Rasm, yozuv va ovoz bir-biriga aniq mos kelsin."""
    else:
        task = """Rasmli post yoz: title va aynan 4 ta item. Har itemda bitta standart emoji va unga aniq mos text (26 belgigacha, emojisiz)."""
    base = (f"{task}\ntitle: 32 belgigacha, emojisiz. hashtags: 3-5 ta.\nBugungi yo'nalish: {theme}\n"
            f"Yaqinda chiqqan, takrorlama: {json.dumps(recent, ensure_ascii=False)}")
    note = ""
    for attempt in range(3):
        d = _ask(RULES, base + note, REEL if kind == "reel" else POST)
        bad = problems(kind, d)
        if not bad:
            v = _ask("Sen bolalar kontentining qat'iy muharririsan. Kontentni yozuvchidan mustaqil bahola.",
                     f"Shu kontent {config.AGE} yoshli bolalarga e'lon qilinadi. ok=true faqat: faktlar to'g'ri, "
                     f"sanoq va rasm-matn mos, til xatosiz, mazmun xavfsiz va quyidagi qoidalarga mos bo'lsa.\n{RULES}\n\n"
                     f"Kontent:\n{json.dumps(d, ensure_ascii=False)}", VERDICT)
            if v["ok"]:
                return d
            bad = [v["reason"]]
        print(f"{attempt + 1}-urinish rad etildi: {bad}")
        note = f"\n\nOldingi variant rad etildi: {bad}. Shu kamchiliklarsiz yangisini yoz."
    raise RuntimeError("3 urinishda ham tekshiruvdan o'tmadi. Bugun hech narsa joylanmaydi.")
