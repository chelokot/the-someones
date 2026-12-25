#!/bin/sh
set -e
cd "$(dirname "$0")"
mkdir -p build/pages
blood build --release client --target wasm32-unknown-unknown --emit cdylib -o build/pages/game.wasm
blood build --release server.main -o build/server
cp pages/* build/pages/
exec build/server "${1:-8080}" "${2:-yard.txt}" build/pages
