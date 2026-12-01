#!/usr/bin/env python3
"""Turn a two-voice script into an MP3.

    python3 tools/make_episode.py SCRIPT.txt OUT.mp3 --models MODEL_DIR [--title "..."]

Script format: one line per turn, "EMMA: text" or "GEORGE: text".

MODEL_DIR must hold kokoro-v1.0.onnx and voices-v1.0.bin from
https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0
Requires: pip install kokoro-onnx soundfile, plus ffmpeg on the PATH.
"""
import argparse, os, subprocess, sys, tempfile

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

VOICES = {"EMMA": "bf_emma", "GEORGE": "bm_george"}
SAME_SPEAKER_GAP = 0.45   # seconds of silence when the same voice continues
CHANGE_SPEAKER_GAP = 0.30


def main():
    p = argparse.ArgumentParser()
    p.add_argument("script")
    p.add_argument("out")
    p.add_argument("--models", required=True)
    p.add_argument("--title", default="")
    p.add_argument("--show", default="The Compounder")
    a = p.parse_args()

    k = Kokoro(os.path.join(a.models, "kokoro-v1.0.onnx"),
               os.path.join(a.models, "voices-v1.0.bin"))
    turns = []
    with open(a.script, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            who, sep, text = line.partition(":")
            if not sep or who not in VOICES:
                sys.exit(f"Line {n}: expected 'EMMA:' or 'GEORGE:'")
            turns.append((who, text.strip()))

    parts, sr, prev = [], 24000, None
    for i, (who, text) in enumerate(turns, 1):
        audio, sr = k.create(text, voice=VOICES[who], speed=1.0, lang="en-gb")
        if prev is not None:
            gap = SAME_SPEAKER_GAP if who == prev else CHANGE_SPEAKER_GAP
            parts.append(np.zeros(int(sr * gap), dtype=audio.dtype))
        parts.append(audio)
        prev = who
        print(f"{i}/{len(turns)} {who}", flush=True)

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        wav = tmp.name
    try:
        sf.write(wav, np.concatenate(parts), sr)
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", wav,
             "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "44100", "-ac", "1", "-b:a", "80k",
             "-metadata", f"title={a.title}", "-metadata", f"artist={a.show}",
             "-metadata", f"album={a.show}", a.out],
            check=True)
    finally:
        os.unlink(wav)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
