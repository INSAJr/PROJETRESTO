"""Incruste le sticker animé + les illustrations dans la vidéo OPENMIND'Z.

Usage :
  python3 render_video.py SOURCE.mov SORTIE.mp4
  python3 render_video.py SOURCE.mov apercu.png --frame 48.5   # une seule image
"""
import argparse
import math
import subprocess
import sys

import numpy as np
from PIL import Image

from lib import (CYAN, MAGENTA, ILLUSTRATIONS, clamp, ease_in_back, ease_out_back,
                 ease_out_cubic, load_sticker, paste_anchor, sparkles, transform)

W, H, FPS = 1080, 1920, 30

# Moments clés (secondes) -> illustration affichée à côté du sticker
SEGMENTS = [
    (0.6, 3.0, "globe"),        # Imagine un MONDE…
    (8.9, 10.7, "robot"),       # … À TA PLACE.
    (12.6, 15.9, "puce_ia"),    # L'INTELLIGENCE ARTIFICIELLE
    (17.7, 20.4, "chrono"),     # en quelques SECONDES
    (20.9, 22.9, "question"),   # une question se POSE :
    (26.6, 30.4, "metiers"),    # métiers… DISPARAÎTRE / CHANGER
    (32.0, 34.7, "attention"),  # RETARD / MAIS ATTENTION…
    (47.6, 51.8, "danger"),     # Le véritable DANGER
    (52.8, 55.4, "evoluer"),    # REFUSE D'ÉVOLUER
    (56.8, 60.9, "ampoule"),    # TE REMPLACER / APPRENDRE À L'UTILISER
]

STICKER_W = 660
STICKER_X = 800             # ancre bas-centre du sticker
STICKER_Y = H + 70          # légèrement sous le cadre : la coupe du buste reste cachée
ILL_X, ILL_Y = 255, 1565    # centre des illustrations
ENTER, EXIT = 0.5, 0.35


def voice_envelope(src):
    """Volume de la voix par image (0..1), pour faire « vivre » le sticker."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-ac", "1", "-ar", "48000",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = 48000 // FPS
    frames = len(a) // n
    rms = np.sqrt((a[: frames * n].reshape(frames, n) ** 2).mean(1))
    rms = np.convolve(rms, np.ones(3) / 3, mode="same")
    return rms / (np.percentile(rms, 95) + 1e-6)


def draw_segment(canvas, sticker, u, D, name, voice):
    # --- sticker : entrée en rebond, respiration, sortie vers le bas
    dy = max(-22.0, (1 - ease_out_back(u / ENTER, 1.4)) * 820)   # rebond limité : la coupe reste hors champ
    v = u - (D - EXIT)
    if v > 0:
        dy += ease_in_back(v / EXIT) * 820
    settle = 1 - ease_out_cubic(u / 0.9)
    angle = 7 * settle * math.cos(u * 11) + 1.4 * math.sin(2 * math.pi * u / 2.6)
    land = math.sin(math.pi * clamp((u - ENTER * 0.7) / 0.28))     # petit écrasement à l'atterrissage
    sy = 1 + 0.012 * math.sin(2 * math.pi * u / 1.7) + 0.018 * clamp(voice) - 0.05 * land
    sx = 1 - 0.006 * math.sin(2 * math.pi * u / 1.7) + 0.03 * land
    im, ax, ay = transform(sticker, 1.0, angle, sx, sy)
    paste_anchor(canvas, im, ax, ay, STICKER_X, STICKER_Y + dy)

    # --- illustration : pop décalé, flottement, sortie en rétrécissant
    w = u - 0.15
    if w <= 0:
        return
    s = ease_out_back(w / 0.5, 2.0)
    out = u - (D - EXIT - 0.05)
    if out > 0:
        s *= 1 - ease_in_back(out / EXIT)
    if s <= 0.01:
        return
    ill = ILLUSTRATIONS[name](w)
    rot = -14 * (1 - ease_out_cubic(w / 0.6)) + 3 * math.sin(2 * math.pi * u / 2.2)
    im, ax, ay = transform(ill, s, rot)
    paste_anchor(canvas, im, ax, ay, ILL_X, ILL_Y + 200 + 10 * math.sin(2 * math.pi * u / 1.8))

    if s > 0.6:
        sparkles(canvas, u, [(ILL_X - 185, ILL_Y - 170, 20, CYAN), (ILL_X + 190, ILL_Y - 150, 15, MAGENTA),
                             (ILL_X - 170, ILL_Y + 150, 13, MAGENTA), (ILL_X + 175, ILL_Y + 175, 18, CYAN)],
                 seed=hash(name) % 7)


def active(t):
    for t0, t1, name in SEGMENTS:
        if t0 <= t <= t1:
            return t - t0, t1 - t0, name
    return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("src")
    p.add_argument("out")
    p.add_argument("--frame", type=float)
    args = p.parse_args()

    sticker, _ = load_sticker(STICKER_W)
    env = voice_envelope(args.src)

    if args.frame is not None:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(args.frame), "-i", args.src, "-frames:v", "1",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        canvas = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
        seg = active(args.frame)
        if seg:
            draw_segment(canvas, sticker, *seg, env[min(len(env) - 1, int(args.frame * FPS))])
        canvas.convert("RGB").save(args.out)
        return

    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", args.src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", args.src, "-map", "0:v", "-map", "1:a",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", "-c:a", "aac", "-b:a", "192k", "-shortest", args.out],
                           stdin=subprocess.PIPE)
    size = W * H * 3
    i = 0
    while True:
        buf = dec.stdout.read(size)
        if len(buf) < size:
            break
        t = i / FPS
        seg = active(t)
        if seg:
            canvas = Image.frombytes("RGB", (W, H), buf).convert("RGBA")
            draw_segment(canvas, sticker, *seg, env[min(len(env) - 1, i)])
            buf = canvas.convert("RGB").tobytes()
        enc.stdin.write(buf)
        i += 1
        if i % 150 == 0:
            print(f"{t:5.1f}s", file=sys.stderr, flush=True)
    enc.stdin.close()
    enc.wait()
    dec.wait()


if __name__ == "__main__":
    main()
