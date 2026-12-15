#!/bin/sh
# Очередь картинок без остановок (Артём 15.12: «делай без остановок»).
# Сначала ChatGPT на claude-vps (gen_gpt.py), на его лимите (код 5) – Codex на маке (gen.py, запасной путь).
# Оба в лимите – ждём 30 мин и снова. Сеть пропала (код 1) – ждём 5 мин. Готовые кадры не перерисовываются.
# Запуск: nohup setsid caffeinate -i sh kartinki_glm/ochered_mix.sh 127 ... 219 &
cd "$(dirname "$0")/.." || exit 1
LOG=kartinki_glm/hod-gpt.log
t() { date '+%F %T'; }
nedostayet() { python3 -c "
import sys; sys.path.insert(0,'kartinki_glm'); from plan import PLAN; from pathlib import Path
print(sum(1 for n in sys.argv[1:] for i in range(len(PLAN[int(n)][1])) if not (Path('kartinki_glm/out')/f'{PLAN[int(n)][0]}-{i}.png').exists()))" "$@"; }
for krug in $(seq 1 500); do
  python3 kartinki_glm/gen_gpt.py "$@" >> "$LOG" 2>&1; G=$?
  [ "$(nedostayet "$@")" = 0 ] && { echo "$(t) очередь закончена" >> "$LOG"; exit 0; }
  if [ $G -eq 4 ]; then
    ~/.claude/shablony/avariya.sh "Balance картинки" "нет входа в ChatGPT на claude-vps – рисую дальше через Codex" "Claude, нужен вход Артёма" >/dev/null 2>&1
  fi
  if [ $G -eq 5 ] || [ $G -eq 4 ]; then
    echo "$(t) ChatGPT код $G – рисую через Codex" >> "$LOG"
    python3 kartinki_glm/gen.py "$@" >> "$LOG" 2>&1; C=$?
    [ "$(nedostayet "$@")" = 0 ] && { echo "$(t) очередь закончена" >> "$LOG"; exit 0; }
    echo "$(t) Codex код $C – жду 30 мин" >> "$LOG"; sleep 1800
  else
    echo "$(t) ChatGPT код $G – повтор через 5 мин" >> "$LOG"; sleep 300
  fi
done
