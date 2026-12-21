#!/bin/zsh
# 21.12 (3): реформер Адмирала – после пачки dorisovat.sh (лимит Codex)
cd ~/Sites/balance-stati/geo/storis
P=$(cat gen/pid-c.txt); while kill -0 $P 2>/dev/null; do sleep 30; done
python3 gen_storis.py adm-gruppovye-2 > gen/log-2112d.txt 2>&1
