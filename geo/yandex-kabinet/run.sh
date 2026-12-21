#!/usr/bin/env bash
# run.sh <шаг.mjs> – тело шага получает pg (вкладка yandex.ru/sprav). Браузер НЕ закрываем: close() у connectOverCDP гасит Chrome (21.12).
cd ~/tools/ya-sprav
{
cat <<'H'
import { chromium } from "/home/omniadmin/tools/vps-browser/node_modules/playwright-core/index.mjs";
const b = await chromium.connectOverCDP("http://127.0.0.1:9226");
const ctx = b.contexts()[0];
let pg = ctx.pages().find(p => p.url().includes("yandex.ru/sprav")) || await ctx.newPage();
try {
H
cat "$1"
echo '} catch (e) { console.log("ОШИБКА", e.message); }'
echo 'process.exit(0);'
} > ./_step.mjs
timeout 170 ~/.nvm/versions/node/v24.21.0/bin/node ./_step.mjs
