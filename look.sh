#!/bin/sh
set -e
cd "$(dirname "$0")"
mkdir -p build
blood build --dev eye.main -o build/eye
exec build/eye "$@"
