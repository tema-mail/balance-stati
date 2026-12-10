#!/bin/bash
# Ждёт, пока Вордстат XMLRiver выйдет с обновления, потом снимает всё. До 6 часов.
cd "$(dirname "$0")/.." || exit 1
for i in $(seq 1 36); do
  r=$(python3 -c "import spros,json;o=spros.snyat('массаж спины','35',{'n':0});print('ok' if 'popular' in o else o.get('error','?'))")
  echo "$(date '+%H:%M') проба: $r"
  if [ "$r" = ok ]; then python3 spros.py; echo "КОНЕЦ $?"; exit 0; fi
  sleep 600
done
echo "КОНЕЦ: сервис не ожил за 6 часов"
