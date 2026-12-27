#!/data/data/com.termux/files/usr/bin/bash
# مشرف البرنامج: يشغّله، ولو وقع لأي سبب يعيد تشغيله لوحده بتأخير
# متدرج، ويمنع تشغيل نسختين مع بعض (جلسة تيليجرام واحدة بس).
# الإيقاف المقصود: ملف data/stop.requested أو Ctrl+C أو termux/stop.sh
cd "$(dirname "$0")/.." || exit 1
mkdir -p data/thumbs
LOCK="data/.supervisor.lock"
LOG="data/supervisor.log"
STOP="data/stop.requested"

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$LOG"; }

# قفل نسخة واحدة: مجلد ذري، ولو القفل قديم وصاحبه ميت يتشال.
if ! mkdir "$LOCK" 2>/dev/null; then
  OLD_PID="$(cat "$LOCK/pid" 2>/dev/null)"
  if [ -n "$OLD_PID" ] && kill -0 "$OLD_PID" 2>/dev/null; then
    log "المشرف شغال أصلًا (pid $OLD_PID) — مش هنشغّل نسخة تانية"
    exit 0
  fi
  rm -rf "$LOCK"
  mkdir "$LOCK" 2>/dev/null || exit 0
fi
echo $$ > "$LOCK/pid"

CHILD=""
cleanup() {
  [ -n "$CHILD" ] && kill "$CHILD" 2>/dev/null
  rm -rf "$LOCK"
  command -v termux-wake-unlock >/dev/null 2>&1 && termux-wake-unlock
}
trap 'log "المشرف اتوقف بإشارة"; cleanup; exit 0' INT TERM
trap cleanup EXIT

# يمنع أندرويد ينيم البرنامج في الخلفية (لو الإضافة موجودة).
command -v termux-wake-lock >/dev/null 2>&1 && termux-wake-lock

# سجل ما يكبرش بلا حدود: فوق 512KB يتقص لآخر 200 سطر.
if [ -f "$LOG" ] && [ "$(wc -c < "$LOG")" -gt 524288 ]; then
  tail -n 200 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"
fi

DELAY=2
while :; do
  if [ -f "$STOP" ]; then
    log "فيه طلب إيقاف — المشرف واقف لحد ما يتشغل يدوي"
    break
  fi
  START=$(date +%s)
  log "تشغيل البرنامج"
  python3 -u -m app.main >> "$LOG" 2>&1 &
  CHILD=$!
  echo "$CHILD" > data/program.pid
  wait "$CHILD"
  CODE=$?
  CHILD=""
  RAN=$(( $(date +%s) - START ))
  if [ -f "$STOP" ]; then
    log "البرنامج وقف بطلب إيقاف (كود $CODE)"
    break
  fi
  # اشتغل ثابت فترة طويلة وبعدين وقع: نرجع للتأخير الصغير.
  [ "$RAN" -ge 120 ] && DELAY=2
  log "البرنامج وقع بعد ${RAN}ث (كود $CODE) — إعادة تشغيل بعد ${DELAY}ث"
  sleep "$DELAY"
  DELAY=$(( DELAY * 2 ))
  [ "$DELAY" -gt 60 ] && DELAY=60
done
