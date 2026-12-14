"""План картинок январских статей (127+, 14.12.2026): сцена и исходник берутся из шапки статьи –
поля img0–img3 вида «…добавь в кадр сцену – <сцена>. Интерьер… Исходник: refs/3d/<клуб>/<файл>.jpg».
Отдельно план не ведём: шапка – единственный источник, primenit.py впишет те же подписи."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def plan_yanvar(s_nomera: int = 127) -> dict:
    plan = {}
    for f in sorted((ROOT / "stati").glob("*.md")):
        n = int(f.name.split("-")[0])
        if n < s_nomera:
            continue
        t = f.read_text(encoding="utf8")
        slug = re.search(r"^slug: (\S+)", t, re.M).group(1)
        kadry = []
        for i in range(4):
            m = re.search(rf"^img{i}: .*?сцену – (.+?)\. Интерьер.*Исходник: (\S+)$", t, re.M)
            if not m:
                break
            kadry.append((m.group(2), m.group(1)))
        if len(kadry) == 4:
            plan[n] = (slug, kadry)
    return plan


PLAN_YANVAR = plan_yanvar()
