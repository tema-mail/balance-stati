#!/usr/bin/env python3
"""Картинки статей через ChatGPT в браузере на claude-vps (подписка Артёма), строго по одной.
Артём 08.12 и 14.12.2026: рисуем в ChatGPT, а не в Codex.
Запуск: python3 kartinki_glm/gen_gpt.py <номер_статьи ...>
Тот же план и промты, что у gen.py: исходник refs/3d/... прикладывается к сообщению (REF).
Результат: kartinki_glm/out/<slug>-<i>.png. Готовые не перерисовывает.
Коды серверного скрипта: 0 готово; 4 нет входа, 5 лимит тарифа – стоп; 7 мало памяти – пауза и повтор."""
import subprocess, sys, time, shlex
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from plan import PLAN, shablon

D = Path(__file__).resolve().parent
ROOT = D.parent
OUT = D / "out"
OUT.mkdir(exist_ok=True)
VPS = "claude-vps"
RDIR = "/home/omniadmin/.ai-browsers/chatgpt/balans"   # исходники и результаты на сервере
SKRIPT = "/home/omniadmin/tools/ai-browsers/chatgpt-kartinka.sh"


def ssh(cmd, timeout=600):
    return subprocess.run(["ssh", "-o", "ConnectTimeout=15", VPS, cmd], capture_output=True, text=True, timeout=timeout)


def odna(slug, i, ref, scena):
    out = OUT / f"{slug}-{i}.png"
    if out.exists() and out.stat().st_size > 50_000:
        return 0
    src = ROOT / ref
    rref = f"{RDIR}/refs/{src.name}"
    if ssh(f"test -s {shlex.quote(rref)}").returncode != 0:
        subprocess.run(["scp", "-q", str(src), f"{VPS}:{rref}"], check=True)
    rout = f"{RDIR}/out/{slug}-{i}.png"
    prompt = shablon(scena, i)
    for popytka in range(3):
        r = ssh(f"REF={shlex.quote(rref)} {SKRIPT} {shlex.quote(prompt)} {shlex.quote(rout)}", timeout=1200)
        kod = r.returncode
        if kod == 7:
            print("пауза: мало памяти на сервере", flush=True); time.sleep(300); continue
        break
    if kod == 0:
        subprocess.run(["scp", "-q", f"{VPS}:{rout}", str(out)], check=True)
    ok = out.exists() and out.stat().st_size > 50_000
    print(("OK  " if ok else f"FAIL код {kod}"), slug, i, (r.stdout + r.stderr).strip()[-160:] if not ok else "", flush=True)
    return 0 if ok else kod


def main():
    ssh(f"mkdir -p {RDIR}/refs {RDIR}/out")
    for n in [int(x) for x in sys.argv[1:]]:
        slug, kadry = PLAN[n]
        for i, (ref, scena) in enumerate(kadry):
            kod = odna(slug, i, ref, scena)
            if kod == 4:
                print("СТОП: нет входа в ChatGPT на сервере", flush=True); sys.exit(4)
            if kod == 5:
                print("СТОП: лимит картинок ChatGPT, повторить через час", flush=True); sys.exit(5)


if __name__ == "__main__":
    main()
