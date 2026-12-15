#!/bin/sh
# Очередь картинок января через ChatGPT на сервере (gen_gpt.py). Лимит тарифа (код 5) – ждём час и продолжаем.
# Нет входа (код 4) – стоп и авария. Запуск: nohup kartinki_glm/ochered_gpt.sh 127 128 ... &
cd "$(dirname "$0")/.." || exit 1
LOG=kartinki_glm/hod-gpt.log
for popytka in $(seq 1 24); do
  python3 kartinki_glm/gen_gpt.py "$@" >> "$LOG" 2>&1
  KOD=$?
  case $KOD in
    0) echo "$(date '+%F %T') очередь закончена" >> "$LOG"; exit 0 ;;
    5) echo "$(date '+%F %T') лимит ChatGPT – жду час" >> "$LOG"; sleep 3600 ;;
    4) echo "$(date '+%F %T') нет входа в ChatGPT – стоп" >> "$LOG"
       ~/.claude/shablony/avariya.sh "Balance картинки" "нет входа в ChatGPT на claude-vps – очередь картинок января встала" "Claude, нужен вход Артёма"
       exit 4 ;;
    *) echo "$(date '+%F %T') код $KOD – повтор через 5 минут" >> "$LOG"; sleep 300 ;;
  esac
done
