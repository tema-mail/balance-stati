#!/usr/bin/env python3
"""Живые кадры с людьми для сторис ЯК Баланса (Артём 21.12.2026: цвета по направлениям, без звезды, живые фото с людьми).
Основа – настоящий кадр истории (фотобанк или 3D-тур клуба), интерьер не меняем, добавляем обычных людей.
Генерация – Codex по подписке (gen_prays_gpt.codex), бесплатно. Кадр – gen/<slug>.png.
  python3 gen_storis.py imp-zal-1 imp-zal-2 …   (без аргументов – все)"""
import sys
from pathlib import Path
from PIL import Image, ImageOps
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "prays"))
import gen_prays_gpt as g

TUT = Path(__file__).resolve().parent
OUT = TUT / "gen"
g.OUT = OUT
OBSHCHEE = ("Edit this photo. Keep the room exactly as it is: the same interior, equipment, walls, floor, ceiling, lights and camera angle. "
            "Make it a sharp, high-quality realistic photo like a professional fitness club photoshoot, natural skin, correct hands and anatomy, "
            "no text, no logos, no watermarks. Vertical portrait 9:16. Keep the upper and lower parts of the frame calm, people in the middle. "
            "People look like ordinary Russian club members: European appearance, normal healthy builds, no bodybuilders, no exaggerated muscles, "
            "modest sportswear. ")
J = {
"imp-zal-1": ("imperial/img/zal-1.jpg", "Add a few ordinary club members training on the machines across the gym: a woman on a leg press, a man on a cable machine, a woman walking between the machines."),
"imp-zal-2": ("imperial/img/zal-2.jpg", "Add several ordinary club members in different zones of the gym: one with dumbbells, one on a machine, one stretching on a mat."),
"imp-zal-3": ("imperial/img/zal-3.jpg", "Add a young woman in a T-shirt and leggings running on the nearest treadmill, smiling, and a man walking on the treadmill behind her."),
"imp-zal-4": ("imperial/img/zal-4.jpg", "Add an ordinary young man doing battle ropes and a woman doing a box jump nearby, both in plain sportswear."),
"imp-zal-5": ("imperial/img/zal-5.jpg", "Add a friendly male trainer in a dark club T-shirt showing a woman in a T-shirt and leggings how to use the machine, she sits on it and listens."),
}


def osnova(src, slug):
    """Горизонтальный кадр – в вертикаль 9:16 по центру, чтобы Codex сразу рисовал под сторис."""
    im = ImageOps.exif_transpose(Image.open(TUT / src)).convert("RGB")
    w, h = im.size
    if w > h:
        nw = int(h * 9 / 16); x = (w - nw) // 2; im = im.crop((x, 0, x + nw, h))
    tmp = Path("/tmp") / f"ref-{slug}.jpg"; im.save(tmp, quality=92); return tmp


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for slug in sys.argv[1:] or list(J):
        if (OUT / f"{slug}.png").exists(): print("есть", slug); continue
        src, scena = J[slug]
        kod = g.codex(slug, osnova(src, slug), OBSHCHEE + scena)
        print(("OK  " if kod == 0 else f"FAIL код {kod}"), slug, flush=True)
        if kod == 5: print("СТОП: лимит"); break
    print("КОНЕЦ")
