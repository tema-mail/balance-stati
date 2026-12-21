#!/bin/bash
# 21.12 (4-й круг): вход не сквозь стекло, на дорожке лицом к консоли
cd ~/Sites/balance-stati/geo/storis && python3 gen_storis.py imp-kak-projti-3 imp-zal-3
cd ~/Sites/balance-stati/geo/prays && DVIZHOK=codex python3 gen_prays_gpt.py adm-3mes adm-dnevnaya adm-6mes
echo ВСЁ
