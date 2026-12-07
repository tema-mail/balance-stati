#!/usr/bin/env python3
"""Генерация картинок статей GLM через Codex imagegen (подписка, бесплатно), строго по одной.
Запуск: python3 kartinki_glm/gen.py [номер_статьи ...]  – без номеров все из plan.py.
Результат: kartinki_glm/out/<slug>-<i>.png, лог – kartinki_glm/log/. Готовые не перегенерирует."""
import subprocess, sys, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from plan import PLAN, shablon

D = Path(__file__).resolve().parent
ROOT = D.parent
OUT, LOG = D / "out", D / "log"
OUT.mkdir(exist_ok=True); LOG.mkdir(exist_ok=True)


def odna(slug: str, i: int, ref: str, scena: str) -> bool:
    out = OUT / f"{slug}-{i}.png"
    if out.exists() and out.stat().st_size > 50_000:
        return True
    prompt = shablon(scena, i)
    zadanie = (f"Возьми картинку {ROOT / ref} как референс и отредактируй её в imagegen. "
               "Текст между маркерами передай дословно, символ в символ. Не перефразируй, не сокращай, не дополняй.\n\n"
               f"=== НАЧАЛО ПРОМТА ===\n{prompt}\n=== КОНЕЦ ПРОМТА ===\n\n"
               f"Сохрани результат как {out}\nЗатем скажи, приложил ли референс.")
    with open(LOG / f"{slug}-{i}.txt", "w") as log:
        subprocess.run(["codex", "exec", "-m", "gpt-5.6-sol", "-c", "model_reasoning_effort=low",
                        "-s", "workspace-write", "-C", str(D), "--skip-git-repo-check", zadanie],
                       stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, timeout=900)
    ok = out.exists() and out.stat().st_size > 50_000
    print(("OK  " if ok else "FAIL"), slug, i, flush=True)
    if not ok and "usage limit" in (LOG / f"{slug}-{i}.txt").read_text(errors="ignore"):
        print("СТОП: лимит подписки Codex", flush=True)
        sys.exit(2)
    return ok


def main():
    nomera = [int(x) for x in sys.argv[1:]] or sorted(PLAN)
    for n in nomera:
        slug, kadry = PLAN[n]
        for i, (ref, scena) in enumerate(kadry):
            try:
                odna(slug, i, ref, scena)
            except subprocess.TimeoutExpired:
                print("FAIL (таймаут)", slug, i, flush=True)
    # дубли (параллельные и даже последовательные прогоны путали файлы)
    md5 = {}
    for p in sorted(OUT.glob("*.png")):
        h = hashlib.md5(p.read_bytes()).hexdigest()
        if h in md5:
            print("ДУБЛЬ", p.name, "=", md5[h], flush=True)
        md5[h] = p.name


if __name__ == "__main__":
    main()
