#!/data/data/com.termux/files/usr/bin/bash
cd "$(dirname "$0")/.." || exit 1
mkdir -p data/thumbs
exec python3 -u -m app.main
