#!/data/data/com.termux/files/usr/bin/bash
# إيقاف مقصود: المشرف ما يعيدش التشغيل لحد ما يتشغل يدوي بالزرار.
cd "$(dirname "$0")/.." || exit 1
mkdir -p data
touch data/stop.requested
SUP_PID="$(cat data/.supervisor.lock/pid 2>/dev/null)"
PROG_PID="$(cat data/program.pid 2>/dev/null)"
[ -n "$PROG_PID" ] && kill "$PROG_PID" 2>/dev/null
[ -n "$SUP_PID" ] && kill "$SUP_PID" 2>/dev/null
echo "البرنامج اتوقف. للتشغيل تاني دوس أيقونة Shoozy أو: bash ~/rules-tester/termux/start.sh"
