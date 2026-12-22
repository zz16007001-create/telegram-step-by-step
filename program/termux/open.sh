#!/data/data/com.termux/files/usr/bin/bash
# يفتح رابط دخول الواجهة مرة واحدة؛ بعدها الكوكي ثابت حتى بعد التحديث.
cd "$(dirname "$0")/.." || exit 1
LINK_FILE="data/login-link.txt"
if [ ! -f "$LINK_FILE" ]; then
  echo "البرنامج مش شغال لسه — شغّله الأول: bash ~/rules-tester/termux/run.sh"
  exit 1
fi
URL="$(head -n 1 "$LINK_FILE" | tr -d ' \t\r\n')"
case "$URL" in
  http://127.0.0.1:8777/login?code=*) ;;
  *) echo "رابط الدخول مش جاهز — شغّل البرنامج الأول"; exit 1 ;;
esac
if command -v termux-open-url >/dev/null 2>&1; then
  termux-open-url "$URL"
else
  echo "افتح الرابط ده في المتصفح مرة واحدة:"
  echo "$URL"
fi
