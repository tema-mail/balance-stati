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
IMPZ = "05_Империал/Зун Фитнес-клуб BALANCE Fitness Family & SPA на Бородинской улице (1)/"
OBSHCHEE = ("Edit this photo. Keep the room exactly as it is: the same interior, equipment, walls, floor, ceiling, lights and camera angle. "
            "Realistic photo like a professional fitness club photoshoot, natural skin, correct hands and anatomy, no text, no logos, no watermarks. Square 1:1. ")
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
  "Add a male boxer in red boxing gloves and sports shorts who is punching the heavy bag hard, in a dynamic boxing stance."),
"imp-minisad": ("imp", "Мини-сад для детей с питанием", "05_Империал/для интернета/Игровая Детский клуб Balance Fitness Family & SPA.jpg",
  "Add children aged 3 to 5 who play together with toys and blocks on the floor, a friendly female teacher sits with them."),
"imp-shkola": ("imp", "Подготовка к школе для детей 3–7 лет", IMPZ + "IMG_7193.jpg",
  "Add a lesson: six children aged 5 to 7 sit at the white table writing letters and numbers in workbooks, a female teacher stands near them and helps."),
"imp-boks-deti": ("imp", "Секция бокса для детей 5–14 лет", IMPZ + "IMG_7182.jpg",
  "Add a kids boxing class: five children aged 8 to 12 in boxing gloves practice punches on pads in front of the ring, a male coach holds the pads for one of them."),
"imp-tancy": ("imp", "Танцы для детей 5–14 лет", IMPZ + "IMG_7161.jpg",
  "Add a kids dance class: six girls aged 7 to 10 dance together with arms up, a young female dance teacher leads them."),
"imp-korporativ": ("imp", "Корпоративный фитнес", IMP + "_HOY6246.JPG",
  "Replace the people: a team of six office colleagues, men and women aged 25 to 40 in sportswear, do a group functional workout together, smiling, a trainer leads them."),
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
        im = ImageOps.exif_transpose(Image.open(FB / osnova)).convert("RGB"); im.thumbnail((1600, 1600)); im.save(tmp, quality=90)
        kod = codex(slug, tmp, OBSHCHEE + scena)
        print(("OK  " if kod == 0 else f"FAIL код {kod}"), slug, flush=True); return kod
    rref = f"{RDIR}/refs/{slug}.jpg"
    from PIL import Image, ImageOps
    tmp = Path("/tmp") / f"ref-{slug}.jpg"
    im = ImageOps.exif_transpose(Image.open(FB / osnova)).convert("RGB"); im.thumbnail((1600, 1600)); im.save(tmp, quality=90)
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
