#!/bin/zsh
# 21.12: дорисовать кадры после сброса лимита Codex (12:14)
cd ~/Sites/balance-stati/geo/storis
while [ "$(date +%H%M)" -lt 1220 ]; do sleep 60; done
python3 gen_storis.py abr-gruppovye-1 abr-gruppovye-3 abr-deti-3 abr-kafe-1 abr-karty-1 adm-zal-1 adm-deti-1 imp-karty-4 > gen/log-2112c.txt 2>&1
