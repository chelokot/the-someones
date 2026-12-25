#!/bin/sh
set -e
cd "$(dirname "$0")"
mkdir -p build
blood build --release desk.main -o build/desk
exec build/desk "${1:-localhost:8080}"
