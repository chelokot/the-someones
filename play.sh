#!/bin/sh
set -e
cd "$(dirname "$0")"
mkdir -p build/web
blood build --release web --target wasm32-unknown-unknown --emit cdylib -o build/web/game.wasm
blood build --release server.main -o build/server
cp web/index.html web/page.js web/letters.ttf web/*.net web/*.bin build/web/
exec build/server "${1:-8080}" "${2:-yard.txt}" build/web
