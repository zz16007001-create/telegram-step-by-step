#!/data/data/com.termux/files/usr/bin/bash
# التشغيل اليدوي القديم بقى عن طريق المشرف: لو البرنامج وقع يعيد
# تشغيله لوحده، وCtrl+C يوقفه وقفة مقصودة.
cd "$(dirname "$0")/.." || exit 1
rm -f data/stop.requested
exec bash termux/supervisor.sh
