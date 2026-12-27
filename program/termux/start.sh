#!/data/data/com.termux/files/usr/bin/bash
# زرار الطوارئ اليدوي: لو البرنامج شغال يفتحه بس، ولو واقف يشغّله
# في الخلفية ويستنى لما يبقى جاهز وبعدين يفتحه في المتصفح.
# الضغط مرتين بسرعة آمن: المشرف بيمنع نسخة تانية.
cd "$(dirname "$0")/.." || exit 1
mkdir -p data/thumbs

healthy() {
  python3 - <<'PY' >/dev/null 2>&1
import json, urllib.request
try:
    with urllib.request.urlopen("http://127.0.0.1:8777/healthz", timeout=2) as r:
        data = json.loads(r.read().decode())
    raise SystemExit(0 if data.get("app") == "shoozy" and data.get("ok") else 1)
except Exception:
    raise SystemExit(1)
PY
}

open_program() {
  URL="http://127.0.0.1:8777/"
  if [ -f data/login-link.txt ]; then
    LINK="$(head -n 1 data/login-link.txt | tr -d ' \t\r\n')"
    case "$LINK" in
      http://127.0.0.1:8777/login?code=*) URL="$LINK" ;;
    esac
  fi
  if command -v termux-open-url >/dev/null 2>&1; then
    termux-open-url "$URL"
  else
    echo "افتح الرابط ده في المتصفح: $URL"
  fi
}

if healthy; then
  open_program
  exit 0
fi

rm -f data/stop.requested
nohup bash termux/supervisor.sh >> data/supervisor.log 2>&1 &

# نستنى الجاهزية الفعلية قبل الفتح، مش مجرد بدء العملية.
for _ in $(seq 1 60); do
  if healthy; then
    open_program
    exit 0
  fi
  sleep 1
done
echo "البرنامج ما بقاش جاهز خلال دقيقة — شوف data/supervisor.log"
exit 1
