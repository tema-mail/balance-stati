#!/bin/bash
# Полный проход автовыкладки Баланса с сервера (таймер vykladka-balans.timer). Без нейросетей.
set -u
cd "$(dirname "$0")"
L=~/.local/state/vykladka-balans; mkdir -p "$L"
exec 9>"$L/zamok"; flock -n 9 || { echo "$(date '+%F %T') уже идёт проход – пропуск" >> "$L/log.txt"; exit 0; }
for r in sverka yandex dzen kontrol; do   # vk снят 06.12: посты ушли без картинок, ждёт пути с фото
  python3 vykladka.py "$r" >> "$L/log.txt" 2>&1
done
tail -n 2000 "$L/log.txt" > "$L/log.tmp" && mv "$L/log.tmp" "$L/log.txt"
