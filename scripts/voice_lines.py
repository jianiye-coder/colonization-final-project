"""Voice the spoken lines of the walk (#/walk) with Kokoro, offline.

  python3 scripts/voice_lines.py          -> public/audio/voice/<key>.mp3, src/walk/voices.json

Reads every { who: 'Speaker', text: '...' } line in src/walk/{scene,day,bhag,lyle}.ts and voices only
the people in VOICES, plus narration (who '') in the narrator's voice. The player ('You'), documents and
lines spoken in a language the text only reports (Shanghainese, or written in Chinese characters) are left
silent; in narration, Chinese words quoted inside the English are skipped and the English is read.
A line's key is FNV-1a (32-bit, over UTF-8) of "who|text", the same as voiceKey() in src/walk/voice.ts,
so editing a line's text makes it silent until this script is run again.

Needs kokoro-onnx, soundfile and ffmpeg, plus the model files in ~/.cache/kokoro/.
"""
import json
import os
import re
import subprocess
import sys

import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = [os.path.join(ROOT, "src/walk", f) for f in ("scene.ts", "day.ts", "bhag.ts", "lyle.ts")]
OUT = os.path.join(ROOT, "public/audio/voice")
MANIFEST = os.path.join(ROOT, "src/walk/voices.json")
MODEL = os.path.expanduser("~/.cache/kokoro/kokoro-v1.0.onnx")
VOICEBANK = os.path.expanduser("~/.cache/kokoro/voices-v1.0.bin")

# speaker -> (Kokoro voice, phoneme language, speed)
VOICES = {
    "Sergeant Rowe": ("bm_george", "en-gb", 1.0),   # British sergeant
    # the Chinese speakers in plain English voices, told apart by timbre (Jenny: no Chinese-accented English);
    # median pitch of each, measured: fenrir ~145 Hz, michael ~120 Hz, onyx ~89 Hz
    "Mr. Chen": ("am_michael", "en-us", 0.97),      # the comprador's clerk
    "Chen Liang": ("am_fenrir", "en-us", 1.05),     # 19, a student: the lightest of the three
    "Mr. Wu": ("am_onyx", "en-us", 0.94),           # the piece-goods dealer, older: the deepest
    "A puller": ("am_puck", "en-us", 1.08),         # touting for a fare on Lyle's morning
    "": ("af_heart", "en-us", 1.0),                 # the narrator
}

# how a word is said, where the text spells it as read (the subtitle keeps the spelling)
SAY = {
    "Two-six-three": "Two, six, three",  # a constable's number, called digit by digit (Kokoro reads "two sixty-three")
    "Ricsha": "Rickshaw",
    "ricsha": "rickshaw",                 # the period spelling, said the ordinary way
    "Mr. ": "Mister ",                    # Kokoro took the full stop in "Mr." for a sentence end and paused before the name (Jenny)
    "Mrs. ": "Missus ",
    "the shout, “ ”, which means": "the shout:",  # the slogan's Chinese is shown and skipped; the narrator says only its meaning
}

LINE = re.compile(r"who: '([^']*)', text: '([^']*)'")
CJK = re.compile(r"[㐀-鿿]")


def key(who: str, text: str) -> str:
    h = 0x811C9DC5
    for b in f"{who}|{text}".encode("utf-8"):
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


def spoken(who: str, text: str) -> str | None:
    """What is actually said: stage directions and quotation marks out. None if it should stay silent."""
    if re.match(r"\(in Shanghainese", text) or (who and CJK.search(text)):
        return None
    if text.startswith("The crowd takes up the shout"):
        return None  # the crowd itself is heard (public/audio/sfx/chant-zh.mp3), not one narrator reading it (Jenny)
    s = re.sub(r"\([^)]*\)", " ", text) if who else text  # narration keeps its asides
    s = re.sub(r"[\u3400-\u9fff\u3000-\u303f\uff00-\uffef]+[:,]?", " ", s)  # Chinese words quoted in narration
    for w, said in SAY.items():
        s = s.replace(w, said)
    s = s.replace("“", "").replace("”", "").replace("—", ", ").replace("…", "...")
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r" ([,.:])", r"\1", s)
    s = re.sub(r"([.:,])[.:,]+", r"\1", s).strip(" ,:")
    if s and s[-1] not in ".!?”’":
        s += "."
    return s or None


def main():
    lines = {}
    for path in SRC:
        for who, text in LINE.findall(open(path, encoding="utf-8").read()):
            if who in VOICES and (say := spoken(who, text)):
                lines[key(who, text)] = (who, say)
    os.makedirs(OUT, exist_ok=True)
    k = Kokoro(MODEL, VOICEBANK)
    manifest = {}
    for i, (kk, (who, say)) in enumerate(sorted(lines.items())):
        voice, lang, speed = VOICES[who]
        mp3 = os.path.join(OUT, f"{kk}.mp3")
        if not os.path.exists(mp3):
            audio, sr = k.create(say, voice=voice, speed=speed, lang=lang)
            wav = mp3[:-4] + ".wav"
            sf.write(wav, audio, sr)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ac", "1", "-b:a", "64k", mp3], check=True)
            os.remove(wav)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp3],
                                   capture_output=True, text=True, check=True).stdout)
        manifest[kk] = round(dur, 2)
        print(f"{i + 1:3d}/{len(lines)} {who:14s} {dur:4.1f}s  {say[:70]}")
    for f in os.listdir(OUT):  # drop audio for lines that no longer exist
        if f.endswith(".mp3") and f[:-4] not in manifest:
            os.remove(os.path.join(OUT, f))
    json.dump(dict(sorted(manifest.items())), open(MANIFEST, "w"), indent=1)
    print(f"{len(manifest)} lines voiced -> {os.path.relpath(MANIFEST, ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
