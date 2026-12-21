#!/usr/bin/env python3
"""Новые кадры прайса Баланса через ChatGPT в браузере на claude-vps (подписка), строго по одному (Артём 19.12.2026).
Основа – настоящий кадр клуба из фотобанка (REF): интерьер сохраняем, меняем людей и действие.
Запуск: python3 gen_prays_gpt.py <клуб|slug ...>   → kartinki/gen2/<slug>.png; готовые не перерисовывает.
Коды серверного скрипта: 0 готово; 4 нет входа, 5 лимит – стоп; 7 мало памяти – пауза и повтор."""
import shlex, subprocess, sys, time
from pathlib import Path

TUT = Path(__file__).parent
FB = Path.home() / "Library/CloudStorage/GoogleDrive-galimov.artem.ruslanovi4@gmail.com/Мой диск/Deford   Студия/Клиентская папка/Фотобанки/Баланс Фит"
OUT = TUT / "kartinki/gen2"; OUT.mkdir(parents=True, exist_ok=True)
VPS, RDIR, SKRIPT = "claude-vps", "/home/omniadmin/.ai-browsers/chatgpt/balans-prays", "/home/omniadmin/tools/ai-browsers/chatgpt-kartinka.sh"
IMP = "05_Империал/Фотосессия Империал новое 04.2026/Web/"
ABRW = "07_Абрикосово/Фотосессия 26.07.26 Balance_Абрикосово/Web/"
ABR0 = "07_Абрикосово/"
ADMO = "06_Адмирал/Фото с открытия мини/"
ADMZ = "06_Адмирал/Интерьер от ЗУН Мини/"
IMPZ = "05_Империал/Зун Фитнес-клуб BALANCE Fitness Family & SPA на Бородинской улице (1)/"
OBSHCHEE = ("Edit this photo. Keep the room exactly as it is: the same interior, equipment, walls, floor, ceiling, lights and camera angle. "
            "Realistic photo like a professional fitness club photoshoot, natural skin, correct hands and anatomy, no text, no logos, no watermarks. Square 1:1. "
            "People look like ordinary Russian club members: European appearance, normal healthy builds, no bodybuilders, no exaggerated muscles. "
            "Club rules (always): nobody trains in the pool area – in the pool people only swim or relax, dumbbells and fitness exercises only in the gym. "
            "Only staff stand behind the reception counter; clients always stand in front of it on the visitor side. "
            "No massage tables, massage chairs or treatment furniture in the reception or entrance area – only inside treatment rooms. "
            "Do not add, remove or change any equipment; people use machines correctly, as designed. Mirrors show correct reflections of the people and the room. "
            "People never walk through glass walls, glass partitions or closed doors: they enter only through an open doorway or the open turnstile passage. "
            "On a treadmill a person stands facing the console, body straight along the belt, eyes looking straight ahead in the running direction – never running or walking sideways, never turned toward the camera; if the console faces away from the camera, the runner is seen from behind at a three-quarter angle, like a real photo of a running club member. ")
# slug: (клуб, позиция в prays-karty-balance.json, основа из фотобанка, сцена)
J = {
"imp-dnevnaya": ("imp", "Дневной абонемент в фитнес-клуб на 12 месяцев", IMP + "_HOY6260.JPG",
  "Replace the person with a beautiful slim young woman with long hair in a stylish fitted sports top and leggings, smiling, doing a shoulder press with light dumbbells."),
"imp-bezlimit": ("imp", "Безлимитный абонемент в фитнес-клуб на 12 месяцев", IMP + "_HOY6583.JPG",
  "Replace the person with a beautiful fit young woman with a short dark bob haircut in a white sports top and black leggings, confidently doing a barbell deadlift with good technique."),
"imp-6mes": ("imp", "Абонемент в фитнес-клуб на 6 месяцев", IMP + "_HOY6092.JPG",
  "Replace the person with a beautiful young blonde woman in a bright sports top and leggings, training on a gym machine, looking happy and energetic."),
"imp-snizhenie": ("imp", "Персональная тренировка для снижения веса", IMP + "_HOY6221.JPG",
  "Replace the people: a woman in sportswear does kettlebell swings while a male personal trainer stands next to her with a stopwatch, motivating and correcting her."),
"imp-yoga": ("imp", "Йога в группе для начинающих", IMP + "_HOY5537.JPG",
  "Remove the hanging silks and the woman. A calm group yoga class: six women of different ages on yoga mats hold the warrior pose, a female instructor in front shows the pose."),
"imp-stretching": ("imp", "Стретчинг и растяжка в группе", IMP + "_HOY5563.JPG",
  "Remove the hanging silks and the woman. A group stretching class: five women sit on mats doing forward bends and side stretches, a female instructor helps one of them."),
"imp-step": ("imp", "Степ-аэробика в группе", "05_Империал/для интернета/Групповые программы1 Balance Fitness Family & SPA.jpg",
  "Add a group step aerobics class: eight women in sportswear step up onto aerobic step platforms in rows, an energetic female instructor in front of them."),
"imp-boks": ("imp", "Бокс для взрослых в группе", "05_Империал/для интернета/Груша Balance Fitness Family & SPA.jpg",
  "Add an ordinary man of average build, dressed in a grey T-shirt and black sports pants, wearing boxing gloves, who practices punches on the heavy bag in a correct boxing stance. An amateur club member, not a professional boxer."),
"imp-minisad": ("imp", "Мини-сад для детей с питанием", "05_Империал/для интернета/Игровая Детский клуб Balance Fitness Family & SPA.jpg",
  "Add children aged 3 to 5 who play together with toys and blocks on the floor, a friendly female teacher sits with them."),
"imp-shkola": ("imp", "Подготовка к школе для детей 3–7 лет", IMPZ + "IMG_7193.jpg",
  "Add a lesson: six children aged 5 to 7 sit at the white table writing letters and numbers in workbooks, a female teacher stands near them and helps."),
"imp-boks-deti": ("imp", "Секция бокса для детей 5–14 лет", IMPZ + "IMG_7182.jpg",
  "Add a kids boxing class: five children aged 8 to 12 in boxing gloves practice punches on pads in front of the ring, a male coach holds the pads for one of them."),
"imp-tancy": ("imp", "Танцы для детей 5–14 лет", IMPZ + "IMG_7161.jpg",
  "Add a kids dance class: six girls aged 7 to 10 dance together with arms up, a young female dance teacher leads them."),
"imp-korporativ": ("imp", "Корпоративный фитнес в Краснодаре", IMP + "_HOY6246.JPG",
  "Replace the people: a team of six office colleagues, men and women aged 25 to 40, ordinary slim builds, in loose T-shirts and sports pants, do a light group workout with mats and small dumbbells, smiling and talking, a trainer leads them."),
# Абрикосово (голос Артёма 19.12)
"abr-dnevnaya": ("abr", "Дневной абонемент в фитнес-клуб на 12 месяцев", ABRW + "_HOY6741.jpg",
  "Replace the person with a beautiful slim young woman with long light-brown hair in a stylish sports top and leggings, picking up a light dumbbell from the rack and smiling."),
"abr-3mes": ("abr", "Абонемент в фитнес-клуб на 3 месяца", ABRW + "_HOY7046.jpg",
  "Replace the people with three beautiful slim young women in bright sportswear riding the exercise bikes, smiling and talking to each other."),
"abr-detklub": ("abr", "Абонемент в детский клуб на 12 месяцев", ABR0 + "Balance (15).jpg",
  "Add children aged 4 to 7 who play and draw at the small tables and on the green floor, a friendly female teacher sits with them."),
"abr-reformer": ("abr", "Пилатес на реформере в группе", ABR0 + "Balance (49).jpg",
  "Add a small group class: three women in sportswear exercise on the reformer machines, a female pilates instructor helps one of them."),
"abr-pilates": ("abr", "Пилатес в группе", ABRW + "_HOY7160.jpg",
  "Remove the reformer machine and the woman. A group pilates class on mats: five women lie on mats doing a leg-lift pilates exercise, a female instructor shows the movement."),
"abr-funkc": ("abr", "Функциональный тренинг с петлями в группе", ABR0 + "Balance (47).jpg",
  "Add a functional training class: four people do TRX suspension strap exercises (rows and squats) on the hanging loops, a male trainer corrects one of them."),
"abr-step": ("abr", "Степ-аэробика в группе", ABR0 + "Balance (53).jpg",
  "Show the whole studio with these step platforms: a group of seven women do step aerobics on the steps on the floor, an energetic female instructor in front."),
"abr-shkola": ("abr", "Подготовка к школе для детей 3–7 лет", ABR0 + "Balance (12).jpg",
  "Add a lesson: five children aged 5 to 7 sit at the tables writing letters in workbooks, a female teacher helps them."),
"abr-tancy": ("abr", "Танцы для детей 5–14 лет", ABR0 + "Balance (11).jpg",
  "Add a kids dance class: six girls aged 7 to 11 dance in a line on the green floor, raising their arms, a young female teacher dances at the side."),
"abr-lager": ("abr", "Детский лагерь на каникулах в фитнес-клубе – неделя", ABR0 + "Balance (17).jpg",
  "Add a holiday camp scene: eight children aged 6 to 10 in matching T-shirts play an active game on the floor with soft blocks, two young counselors play with them."),
"abr-korporativ": ("abr", "Корпоративный фитнес в Краснодаре", ABRW + "_HOY6773.jpg",
  "Replace the people: a team of colleagues, men and women aged 25 to 40, ordinary builds, in T-shirts and sports pants, do a light group workout together, smiling, a trainer leads them."),
# Адмирал
"adm-dnevnaya": ("adm", "Дневной абонемент в фитнес-клуб на 12 месяцев", ADMO + "photo-0311.jpg",
  "Replace the man with a slim young woman with a dark ponytail in a T-shirt and black leggings running on the same treadmill in exactly the same pose and direction as the man: facing the console, seen from behind at a three-quarter angle, looking straight ahead."),
"adm-bezlimit": ("adm", "Безлимитный абонемент в фитнес-клуб на 12 месяцев", ADMO + "photo-0314.jpg",
  "Replace the people with two beautiful slim young women in stylish sportswear running on the treadmills by the window, one of them smiling at the other."),
"adm-6mes": ("adm", "Абонемент в фитнес-клуб на 6 месяцев", "06_Адмирал/EZ4A2737.jpg",
  "Add a beautiful slim young blonde woman in a white T-shirt and grey leggings in the foreground, walking on the nearest treadmill facing its console and the window, body straight along the belt, seen from behind at a three-quarter angle, looking straight ahead."),
"adm-3mes": ("adm", "Абонемент в фитнес-клуб на 3 месяца", ADMZ + "Balance Адмирал18.jpg",
  "Add a beautiful slim young woman with curly hair in a lilac T-shirt and leggings running on the nearest treadmill facing its console and the window, seen from behind at a three-quarter angle, looking straight ahead."),
"adm-1mes": ("adm", "Абонемент в фитнес-клуб на 1 месяц", ADMZ + "Balance Адмирал21.jpg",
  "Add two beautiful slim young women in bright sportswear riding the exercise bikes in the front, smiling."),
"adm-lfk": ("adm", "ЛФК и восстановление после травм с тренером", ADMO + "photo-0309.jpg",
  "Add a rehabilitation session: a male trainer in a club polo shirt holds and guides the knee of a middle-aged man who does a slow leg exercise with an elastic band on the machine."),
"adm-yoga": ("adm", "Йога в группе для начинающих", ADMZ + "Balance Адмирал16.jpg",
  "Add a beginner yoga class: six women on yoga mats sit in a calm cross-legged pose with hands on knees, a female instructor in front of them."),
"adm-silovaya": ("adm", "Силовая тренировка в группе", ADMO + "photo-0300.jpg",
  "Add a group strength class: five people do squats with light barbells and dumbbells, a male trainer counts the reps. Remove the balloons."),
"adm-krossfit": ("adm", "Кроссфит-тренировка в группе", ADMZ + "Balance Адмирал24.jpg",
  "Add a crossfit class: people do kettlebell swings, box jumps and battle ropes, a male trainer motivates them."),
"adm-akva": ("adm", "Аквааэробика в бассейне", "06_Адмирал/Balance (86).jpg",
  "Add an aqua aerobics class: ten women in swim caps stand waist-deep in the pool doing the same arm exercise, a female instructor shows it on the poolside."),
"adm-akva-nudly": ("adm", "Аквааэробика с нудлами", ADMZ + "Balance Адмирал10.jpg",
  "Add an aqua aerobics class with pool noodles: eight women in swim caps exercise in the water holding colourful foam noodles, instructor on the poolside."),
"adm-akva-sila": ("adm", "Силовая аквааэробика", ADMZ + "Balance Адмирал8.jpg",
  "Add a strength aqua aerobics class: women in swim caps do exercises in the water with foam aqua dumbbells, instructor on the poolside."),
"adm-karate": ("adm", "Каратэ для детей 5–14 лет", ADMZ + "Balance Адмирал25.jpg",
  "Add two children aged 8 and 10 in white karate kimonos with coloured belts practicing a front kick on the tatami, a coach in a black kimono watches them."),
"adm-tancy": ("adm", "Танцы для детей 5–14 лет", "TUT:kartinki/gen/tancy.jpg",
  "Remove the adult woman in the center. Only children aged 7 to 10 dance together in the studio, and a young female teacher stands at the side clapping."),
"adm-lager": ("adm", "Детский лагерь на каникулах в фитнес-клубе – неделя", ADMZ + "Balance Адмирал17.jpg",
  "Keep the orange tiger picture on the wall. Add a holiday camp scene: seven children aged 6 to 10 sit on the sofa and at the tables doing crafts and laughing, a young counselor is with them."),
"adm-korporativ": ("adm", "Корпоративный фитнес в Туапсе", ADMO + "photo-0308.jpg",
  "Replace the people: a team of colleagues, men and women aged 25 to 40, ordinary builds, in T-shirts and sports pants, train together in the gym, smiling, a trainer leads them."),
}


def ssh(cmd, timeout=600):
    return subprocess.run(["ssh", "-o", "ConnectTimeout=15", VPS, cmd], capture_output=True, text=True, timeout=timeout)


def codex(slug, tmp, prompt):
    """Запасной путь (память claude-vps занята): Codex imagegen на маке, подписка. Код 0 – кадр лёг в kartinki/gen2."""
    g = Path("/tmp") / f"codex-{slug}"; g.mkdir(exist_ok=True)
    r = subprocess.run(["codex", "exec", "-m", "gpt-5.6-sol", "-c", "model_reasoning_effort=low", "-s", "workspace-write",
                        "--skip-git-repo-check", "-C", str(g), "-i", str(tmp), "--",
                        "Use your built-in image generation tool to edit the attached photo, then save the edited image as "
                        f"{slug}.png in the current directory. Do not write code. Instructions for the image: {prompt}"],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1500)
    gotov = sorted(g.glob("*.png"), key=lambda f: f.stat().st_mtime)
    if gotov: gotov[-1].replace(OUT / f"{slug}.png"); return 0
    print((r.stdout + r.stderr)[-300:], flush=True); return 5 if "limit" in (r.stdout + r.stderr).lower() else 1


def odin(slug):
    out = OUT / f"{slug}.png"
    if out.exists() and out.stat().st_size > 50_000: return 0
    kl, naz, osnova, scena = J[slug]
    import os
    if os.environ.get("DVIZHOK") == "codex":
        from PIL import Image, ImageOps
        tmp = Path("/tmp") / f"ref-{slug}.jpg"
        im = ImageOps.exif_transpose(Image.open(TUT / osnova[4:] if osnova.startswith("TUT:") else FB / osnova)).convert("RGB"); im.thumbnail((1600, 1600)); im.save(tmp, quality=90)
        kod = codex(slug, tmp, OBSHCHEE + scena)
        print(("OK  " if kod == 0 else f"FAIL код {kod}"), slug, flush=True); return kod
    rref = f"{RDIR}/refs/{slug}.jpg"
    from PIL import Image, ImageOps
    tmp = Path("/tmp") / f"ref-{slug}.jpg"
    im = ImageOps.exif_transpose(Image.open(TUT / osnova[4:] if osnova.startswith("TUT:") else FB / osnova)).convert("RGB"); im.thumbnail((1600, 1600)); im.save(tmp, quality=90)
    subprocess.run(["scp", "-q", str(tmp), f"{VPS}:{rref}"], check=True)
    rout = f"{RDIR}/out/{slug}.png"
    for _ in range(3):
        r = ssh(f"REF={shlex.quote(rref)} {SKRIPT} {shlex.quote(OBSHCHEE + scena)} {shlex.quote(rout)}", timeout=1200)
        if r.returncode == 7: print("пауза: мало памяти", flush=True); time.sleep(300); continue
        break
    if r.returncode == 0: subprocess.run(["scp", "-q", f"{VPS}:{rout}", str(out)], check=True)
    ok = out.exists() and out.stat().st_size > 50_000
    print(("OK  " if ok else f"FAIL код {r.returncode}"), slug, "" if ok else (r.stdout + r.stderr).strip()[-200:], flush=True)
    return 0 if ok else r.returncode


def main():
    import os
    if os.environ.get("DVIZHOK") != "codex": ssh(f"mkdir -p {RDIR}/refs {RDIR}/out")
    spisok = [s for a in sys.argv[1:] for s in ([k for k, v in J.items() if v[0] == a] if a in ("imp", "abr", "adm") else [a])]
    for s in spisok:
        kod = odin(s)
        if kod == 4: print("СТОП: нет входа в ChatGPT", flush=True); sys.exit(4)
        if kod == 5: print("СТОП: лимит ChatGPT, повторить через час", flush=True); sys.exit(5)
    print("КОНЕЦ", flush=True)


if __name__ == "__main__":
    main()
