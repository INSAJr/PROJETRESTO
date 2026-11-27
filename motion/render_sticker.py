"""Sticker animé seul, fond transparent : boucle « idle » + version « entrée ».

Sorties (dossier out/) : .webm (VP9 alpha), .mov (ProRes 4444 alpha), .gif, + PNG des illustrations.
Usage : python3 render_sticker.py
"""
import math
import os
import subprocess

from PIL import Image

from lib import (CYAN, ILLUSTRATIONS, MAGENTA, clamp, ease_out_back, ease_out_cubic, load_sticker,
                 paste_anchor, sparkles, transform)

W, H, FPS = 1000, 1080, 30
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
STAR_SPOTS = [(170, 300, 30, CYAN), (880, 230, 24, MAGENTA), (120, 620, 18, MAGENTA), (900, 560, 20, CYAN)]


def frame(sticker, t, intro):
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    u = t
    dy, settle = 0.0, 0.0
    if intro:
        dy = max(-18.0, (1 - ease_out_back(t / 0.55, 1.4)) * 1100)
        settle = 1 - ease_out_cubic(t / 0.9)
    land = math.sin(math.pi * clamp((t - 0.4) / 0.28)) if intro else 0.0
    # toutes les périodes divisent 4 s -> boucle parfaite
    angle = 6 * settle * math.cos(t * 11) + 1.6 * math.sin(2 * math.pi * u / 4)
    sy = 1 + 0.014 * math.sin(2 * math.pi * u / 2) - 0.05 * land
    sx = 1 - 0.007 * math.sin(2 * math.pi * u / 2) + 0.03 * land
    im, ax, ay = transform(sticker, 1.0, angle, sx, sy)
    paste_anchor(c, im, ax, ay, W / 2 + 40, H + 60 + dy + 8 * math.sin(2 * math.pi * u / 2 + 1))
    if not intro or t > 0.45:
        sparkles(c, t, STAR_SPOTS, rate=2.0)
    return c


def encode(frames_dir, name, n):
    pat = os.path.join(frames_dir, "%04d.png")
    base = os.path.join(OUT, name)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", pat, "-c:v", "libvpx-vp9",
                    "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "28", "-auto-alt-ref", "0", base + ".webm"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", pat, "-c:v", "prores_ks",
                    "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-vendor", "apl0", base + ".mov"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", pat, "-vf",
                    "fps=15,scale=500:-1:flags=lanczos,split[a][b];[a]palettegen=reserve_transparent=1[p];"
                    "[b][p]paletteuse=alpha_threshold=128", "-loop", "0", base + ".gif"], check=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    sticker, _ = load_sticker(820)
    for name, intro, dur in (("sticker_boucle", False, 4.0), ("sticker_entree", True, 2.5)):
        d = os.path.join(OUT, "_frames_" + name)
        os.makedirs(d, exist_ok=True)
        n = round(dur * FPS)
        for i in range(n):
            frame(sticker, i / FPS, intro).save(os.path.join(d, f"{i:04d}.png"))
        encode(d, name, n)
        subprocess.run(["rm", "-rf", d])
    ill_dir = os.path.join(OUT, "illustrations")
    os.makedirs(ill_dir, exist_ok=True)
    for name, f in ILLUSTRATIONS.items():
        f(1.3).save(os.path.join(ill_dir, name + ".png"))


if __name__ == "__main__":
    main()
