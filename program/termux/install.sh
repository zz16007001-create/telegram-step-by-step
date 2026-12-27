#!/data/data/com.termux/files/usr/bin/bash
# تثبيت أول مرة أو فوق الحالي. data/ (جلسة تيليجرام والمفاتيح والإعدادات
# والقواعد المضافة والكاش) لا تُمس أبدًا. بعد أول تثبيت التحديث من داخل البرنامج.
set -e
SRC="$(cd "$(dirname "$0")/.." && pwd)"; DEST="$HOME/rules-tester"
for f in VERSION telegram-channel-rules.json README-AR.md app/main.py app/config.py \
         termux/install.sh termux/run.sh termux/open.sh termux/start.sh \
         termux/supervisor.sh termux/setup-autostart.sh; do
  [ -f "$SRC/$f" ] || { echo "حزمة ناقصة: $f — ما اتلمسش أي برنامج ولا بيانات"; exit 1; }
done
VER="$(tr -d ' \t\r\n' < "$SRC/VERSION")"
pkg install -y python python-pillow
pip install "telethon<2"
mkdir -p "$DEST/data/thumbs"
if [ "$SRC" != "$DEST" ]; then
  STAGE="$DEST/.install-stage-$$"
  rm -rf "$STAGE"; mkdir -p "$STAGE"
  cp -r "$SRC/app" "$SRC/termux" "$STAGE/"
  cp "$SRC/telegram-channel-rules.json" "$SRC/README-AR.md" "$SRC/VERSION" "$STAGE/"
  rm -rf "$DEST/app" "$DEST/termux"
  mv "$STAGE/app" "$DEST/app"; mv "$STAGE/termux" "$DEST/termux"
  cp "$STAGE/telegram-channel-rules.json" "$STAGE/README-AR.md" "$STAGE/VERSION" "$DEST/"
  rm -rf "$STAGE"
fi
chmod +x "$DEST/termux/"*.sh
echo "تم تثبيت الإصدار $VER في $DEST — جلسة تيليجرام وإعداداتك محفوظة"
echo "أول مرة فقط — تسجيل دخول تيليجرام: cd ~/rules-tester && python3 -m app.telegram.reader login"
bash "$DEST/termux/setup-autostart.sh" || true
echo "التشغيل: دوس أيقونة Shoozy أو bash ~/rules-tester/termux/start.sh"
echo "الفتح في المتصفح: bash ~/rules-tester/termux/open.sh"
echo "بعد كده أي تحديث من داخل البرنامج: المزيد ← تحقق من تحديث ← حدّث دلوقتي"
