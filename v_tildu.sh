#!/bin/zsh
# Одна команда вместо трёх ручных шагов (урок 14.12.2026: статьи 13–31.12 были «готово» в заводе, но в Тильду их
# не загрузили, и серверной выкладке было нечего открывать). Без нейросети.
#   ./v_tildu.sh        – загрузить в Тильду черновиками всё, чего там ещё нет, и передать номера в завод
#   ./v_tildu.sh --dry  – только показать, что не загружено
# Дальше статьи открывает сервер сам: claude-vps, zavod-balance-tilda.timer, раз в день 09:45 МСК.
set -euo pipefail
cd "$(dirname "$0")"
slugi=$(python3 - <<'PY'
import re, pathlib
from datetime import datetime
from build import parse
uids = {l.split("\t")[0] for l in pathlib.Path("tilda/raspisanie.tsv").read_text(encoding="utf8").split("\n") if "\t" in l}   # строка расписания пишется последней: есть она – статья загружена целиком
sp = [(datetime.strptime(parse(f)[0]["date"][:10], "%d.%m.%Y"), re.sub(r"^\d+-", "", f.stem))
      for f in pathlib.Path("stati").glob("*.md") if re.sub(r"^\d+-", "", f.stem) not in uids]
# только статьи с 13.12.2026: более ранние вышли до расписания, их в расписании нет, и трогать их нельзя –
# повторная загрузка вернула бы живую статью в черновики
print(" ".join(s for d, s in sorted(sp) if d >= datetime(2026, 12, 13)))
PY
)
if [[ -z "$slugi" ]]; then echo "в Тильду загружено всё"; else echo "не загружено: ${#${=slugi}} – $slugi"; fi
[[ "${1:-}" == "--dry" ]] && exit 0
if [[ -n "$slugi" ]]; then
  python3 tilda_novye.py ${=slugi}
  git add tilda/cdn.json tilda/uids.tsv tilda/raspisanie.tsv tilda/custom-css-backup-*.css
  git commit -q -m "Тильда: статьи загружены черновиками по плану (v_tildu.sh)"
  git push -q
fi
# номера Тильды – в завод: без них серверная выкладка статью не откроет (сверяет номер)
ssh -o ConnectTimeout=20 claude-vps 'sudo -u zavod bash -c "cd /opt/zavod/sayty/balance-stati && git pull -q --ff-only && PYTHONPATH=/opt/zavod/app /opt/zavod/venv/bin/python stati_v_zavod.py /opt/zavod/data/zavod.db stati --s 2026-12-01 | grep -c -i UID"' \
  || { ~/.claude/shablony/avariya.sh "Balance (balance-fit.ru)" "номера Тильды не переданы в завод (v_tildu.sh) – статьи не откроются" "чат статей Баланса"; exit 1; }
echo "готово: черновики в Тильде, номера в заводе, откроет сервер в свой день"
