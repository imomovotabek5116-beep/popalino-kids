"""Ovoz va fon musiqasi. Musiqa kodda yaratiladi, shuning uchun mualliflik huquqi muammosi yo'q."""
import os, subprocess, tempfile, wave
from html import escape
import numpy as np
import requests
import config

SR = 44100


def _tts_file(text, path):
    key, region = os.getenv("AZURE_SPEECH_KEY"), os.getenv("AZURE_SPEECH_REGION")
    if key and region:
        ssml = (f"<speak version='1.0' xml:lang='{config.VOICE[:5]}'><voice name='{config.VOICE}'>"
                f"<prosody rate='-8%' pitch='+6%'>{escape(text)}</prosody></voice></speak>")
        r = requests.post(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1", timeout=60,
                          data=ssml.encode(), headers={"Ocp-Apim-Subscription-Key": key,
                          "Content-Type": "application/ssml+xml", "User-Agent": "bolalar-agent",
                          "X-Microsoft-OutputFormat": "audio-24khz-96kbitrate-mono-mp3"})
        r.raise_for_status()
        open(path, "wb").write(r.content)
    else:
        import edge_tts
        edge_tts.Communicate(text, config.VOICE, rate="-8%", pitch="+12Hz").save_sync(path)


def speak(text):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "a.mp3")
        for attempt in range(3):
            try:
                _tts_file(text, p)
                break
            except Exception:
                if attempt == 2: raise
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                             check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32)


def _note(freq, sec):
    t = np.arange(int(sec * SR)) / SR
    return (np.sin(2*np.pi*freq*t) + .35*np.sin(8*np.pi*freq*t)*np.exp(-t*14)) * np.exp(-t*5) * np.minimum(t*300, 1)


def music(n, seed):
    rng, out, beat = np.random.default_rng(seed), np.zeros(n + 2*SR), .3
    scale = [523.25, 587.33, 659.25, 783.99, 880.0]
    bass = [130.81, 110.0, 87.31, 98.0]
    motif, i = rng.integers(0, 5, 16), 0
    while i*beat*SR < n:
        s = int(i*beat*SR)
        if i % 8 not in (3, 7):
            x = _note(scale[motif[i % 16]], .9); out[s:s+len(x)] += .5*x
        if i % 4 == 0:
            x = _note(bass[(i // 8) % 4]*2, 1.2); out[s:s+len(x)] += .6*x
        i += 1
    out = out[:n]
    fade = min(SR, n); out[-fade:] *= np.linspace(1, 0, fade)
    return (out / max(1e-6, np.abs(out).max())).astype(np.float32)


def build(scenes, seed, out_path, voiced=True):
    """Audio faylni yozadi va har sahna uzunligini (soniya) qaytaradi."""
    parts, lengths = [], []
    for s in scenes:
        v = speak(s["say"]) if voiced else np.zeros(int(SR*2.6), np.float32)
        sec = max(2.6, len(v)/SR + .7)
        sec = round(sec*30)/30
        buf = np.zeros(int(round(sec*SR)), np.float32)
        at = int(.25*SR); buf[at:at+len(v)] = v[:len(buf)-at]
        parts.append(buf); lengths.append(sec)
    voice = np.concatenate(parts)
    if voiced: voice = voice / max(1e-6, np.abs(voice).max()) * .85
    mix = np.clip(voice + music(len(voice), seed) * (.09 if voiced else .4), -1, 1)
    with wave.open(out_path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix*32767).astype("<i2").tobytes())
    return lengths
