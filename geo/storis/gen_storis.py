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
            "modest sportswear. "
            "Club rules (always): nobody trains in the pool area – in the pool people only swim or relax, dumbbells and fitness exercises only in the gym. "
            "Only staff stand behind the reception counter; clients always stand in front of it on the visitor side. "
            "No massage tables, massage chairs or treatment furniture in the reception or entrance area – only inside treatment rooms. "
            "Do not add, remove or change any equipment; people use machines correctly, as designed. Mirrors show correct reflections of the people and the room. "
            "People never walk through glass walls, glass partitions or closed doors: they enter only through an open doorway or the open turnstile passage. "
            "On a treadmill a person stands facing the console, body straight along the belt, eyes looking straight ahead in the running direction – never running or walking sideways, never turned toward the camera; if the console faces away from the camera, the runner is seen from behind at a three-quarter angle, like a real photo of a running club member. ")
J = {
"imp-zal-1": ("imperial/img/zal-1.jpg", "Add a few ordinary club members training on the machines across the gym: a woman on a leg press, a man on a cable machine, a woman walking between the machines."),
"imp-zal-2": ("imperial/img/zal-2.jpg", "Add several ordinary club members in different zones of the gym: one with dumbbells, one on a machine, one stretching on a mat."),
"imp-zal-3": ("imperial/img/zal-3.jpg", "Add a young woman in a T-shirt and leggings running on the nearest treadmill and a man walking on the next treadmill; both face their consoles (away from the camera) and look straight ahead at the consoles, bodies straight along the belts, seen from behind at a three-quarter angle."),
"imp-zal-4": ("imperial/img/zal-4.jpg", "Add an ordinary young man doing battle ropes and a woman doing a box jump nearby, both in plain sportswear."),
"imp-zal-5": ("imperial/img/zal-5.jpg", "Add a friendly male trainer in a dark club T-shirt showing a woman in a T-shirt and leggings how to use the machine, she sits on it and listens."),
}

# Все клубы, 21.12.2026 (Артём: «перерисовывай все»). slug: (основа – кадр истории, сцена)
def _j(kl, sid, n, scena): return (f"{kl}/img/{sid}-{n}.jpg", scena)
PEOPLE = {
# Империал
"imp-kak-projti-3": _j("imperial","kak-projti",3,"Add a woman with a sports bag who has just walked through the open turnstile passage along the blue floor line and comes toward the camera, and a man with a sports bag walking behind her in the same open passage. Nobody stands in or walks through the glass partition or the glass door of the spa shop on the right – it stays closed and empty."),
"imp-kak-projti-4": _j("imperial","kak-projti",4,"Add a friendly female administrator behind the reception desk handing two towels to a smiling woman with a sports bag."),
"imp-bassejn-1": _j("imperial","bassejn",1,"Add a few swimmers in swim caps and modest swimwear swimming in different lanes of the pool."),
"imp-bassejn-2": _j("imperial","bassejn",2,"Add a young mother in a modest one-piece swimsuit holding her toddler in the water, both happy."),
"imp-bassejn-5": _j("imperial","bassejn",5,"Add a woman and a man in bathrobes resting on the loungers, relaxed, chatting."),
"imp-gruppovye-1": _j("imperial","gruppovye",1,"Add a group fitness class of about eight ordinary members following a female instructor in the hall."),
"imp-gruppovye-3": _j("imperial","gruppovye",3,"Add a cycling class: several ordinary members riding the bikes and an instructor in front of them."),
"imp-deti-1": _j("imperial","deti",1,"Add several children aged 4–10 in casual clothes playing in the playroom with a female teacher."),
"imp-deti-2": _j("imperial","deti",2,"Add a caring female nanny playing with a toddler of about one year on the soft floor."),
"imp-deti-3": _j("imperial","deti",3,"Add three children aged 7–9 doing homework at the table with a female teacher helping them."),
"imp-deti-5": _j("imperial","deti",5,"Add a male swimming coach standing at the edge of the pool and three children in swim caps learning to swim with kickboards."),
"imp-spa-1": _j("imperial","spa",1,"Add a smiling female spa administrator and a woman client in a bathrobe in the spa area."),
# "imp-spa-2" – живое фото (DOP в sobrat_storis.py), Артём 21.12: не генерировать
"imp-spa-3": _j("imperial","spa",3,"Add a beautician doing a face care procedure for a relaxed woman lying in the spa room."),
"imp-kafe-1": _j("imperial","kafe",1,"Add a few club members in sportswear sitting at the cafe tables with drinks and food, chatting."),
"imp-karty-4": _j("imperial","karty",4,"Add four ordinary club members stretching on mats after a class, relaxed and smiling, a female coach nearby."),
# "imp-svo-1" – живое фото (DOP в sobrat_storis.py), Артём 21.12: не генерировать
"imp-svo-3": _j("imperial","svo",3,"Add a friendly female manager at the desk talking to a man client, showing him a document."),
"imp-karty-1": _j("imperial","karty",1,"Add a few ordinary members training in the gym, one woman in the foreground smiling."),
# Абрикосово
"abr-kak-projti-2": _j("abricosovo","kak-projti",2,"Add a friendly female administrator behind the reception desk handing two towels to a smiling woman with a sports bag."),
"abr-kak-projti-3": _j("abricosovo","kak-projti",3,"Add a female sales manager talking to a couple of new visitors in the lobby, friendly atmosphere."),
"abr-bassejn-1": _j("abricosovo","bassejn",1,"Add a few swimmers in swim caps and modest swimwear swimming in different lanes of the pool."),
"abr-bassejn-2": _j("abricosovo","bassejn",2,"Add a young mother in a modest one-piece swimsuit holding her toddler in the water, both happy."),
"abr-bassejn-5": _j("abricosovo","bassejn",5,"Add a woman and a man in bathrobes resting on the loungers, relaxed, chatting."),
"abr-zal-1": _j("abricosovo","zal",1,"Add a few ordinary club members training on the machines across the gym."),
"abr-zal-2": _j("abricosovo","zal",2,"Add a woman training on a cable machine and a man with dumbbells in the free weights zone."),
"abr-zal-3": _j("abricosovo","zal",3,"Add a woman running on a treadmill and a man on an elliptical next to her."),
"abr-zal-5": _j("abricosovo","zal",5,"Add a friendly male trainer in a dark club T-shirt showing a woman how to use the machine, she listens."),
"abr-gruppovye-1": _j("abricosovo","gruppovye",1,"Add a group fitness class of about eight ordinary members following a female instructor in the hall."),
"abr-gruppovye-3": _j("abricosovo","gruppovye",3,"Add two ordinary adults sparring lightly in boxing gloves with a coach watching, plain sportswear."),
"abr-deti-1": _j("abricosovo","deti",1,"Add several children aged 4–10 in casual clothes playing in the playroom with a female teacher."),
"abr-deti-3": _j("abricosovo","deti",3,"Add a mother holding a baby in the warm children's pool with a female instructor next to them."),
"abr-kafe-1": _j("abricosovo","kafe",1,"Add a few club members in sportswear sitting at the cafe tables with drinks and food, chatting."),
"abr-karty-1": _j("abricosovo","karty",1,"Add a few ordinary members training in the gym, one woman in the foreground smiling."),
# "abr-svo-1" – живое фото (DOP в sobrat_storis.py), Артём 21.12: не генерировать
"abr-svo-3": _j("abricosovo","svo",3,"Add a friendly female manager talking to a man client, showing him a document."),
# Адмирал
"adm-kak-projti-3": _j("admiral","kak-projti",3,"Add two ordinary club members with sports bags walking in through the entrance, smiling."),
"adm-kak-projti-4": _j("admiral","kak-projti",4,"Add a friendly female administrator behind the reception desk handing two towels to a smiling woman with a sports bag."),
"adm-bassejn-1": _j("admiral","bassejn",1,"Add a few swimmers in swim caps and modest swimwear swimming in different lanes of the pool."),
"adm-bassejn-2": _j("admiral","bassejn",2,"Add a woman and a man in bathrobes resting on the loungers, relaxed, chatting."),
"adm-zal-1": _j("admiral","zal",1,"Add a few ordinary club members training on the machines across the gym."),
# "adm-zal-2" – живое фото (DOP в sobrat_storis.py), Артём 21.12: не генерировать
"adm-sajkl-1": _j("admiral","sajkl",1,"Add a cycling class: several ordinary members riding the bikes and an instructor in front of them."),
"adm-sajkl-3": _j("admiral","sajkl",3,"Add a few ordinary members riding the bikes, smiling, after the class start."),
"adm-gruppovye-1": _j("admiral","gruppovye",1,"Add a group fitness class of about eight ordinary members following a female instructor in the hall."),
"adm-gruppovye-2": _j("admiral","gruppovye",2,"Add one woman in a plain T-shirt and leggings lying on her back on the nearest reformer doing a simple leg press, feet on the footbar, and a female instructor standing beside the reformer and watching. Nobody on the far reformer. Keep both reformers, the wooden chair and the wall mirror exactly as they are; the mirror shows the correct reflection of the two women and the room."),
"adm-deti-1": _j("admiral","deti",1,"Add several children aged 4–10 in casual clothes playing in the playroom with a female teacher."),
"adm-deti-3": _j("admiral","deti",3,"Add a male swimming coach at the edge of the pool and three children in swim caps learning to swim with kickboards."),
"adm-karty-1": _j("admiral","karty",1,"Add a few ordinary members training in the gym, one woman in the foreground smiling."),
# "adm-svo-1" – живое фото (DOP в sobrat_storis.py), Артём 21.12: не генерировать
# "adm-svo-3" – живое фото (DOP в sobrat_storis.py), Артём 21.12: не генерировать
}
J.update(PEOPLE)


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
