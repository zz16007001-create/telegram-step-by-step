#!/data/data/com.termux/files/usr/bin/bash
# تجهيز التشغيل التلقائي والزرار اليدوي مرة واحدة:
# - Termux:Boot يشغّل البرنامج بعد إعادة تشغيل الموبايل وفك القفل.
# - Termux:Widget يحط أيقونة Shoozy على الشاشة للتشغيل اليدوي.
# الملفات دي بتتعمل كمان تلقائيًا أول ما البرنامج يشتغل بعد التحديث،
# فالسكريبت ده للتجهيز اليدوي أو الإصلاح بس.
set -e
cd "$(dirname "$0")/.."
python3 -c "from app.services.autostart import ensure_autostart; ensure_autostart(force=True)"
echo "اتجهز التشغيل التلقائي والزرار اليدوي."
echo "لازم مرة واحدة بس:"
echo "1) ثبّت Termux:Boot وTermux:Widget من نفس مصدر Termux اللي عندك."
echo "2) افتح Termux:Boot مرة واحدة عشان يسمح بالتشغيل بعد الإقلاع."
echo "3) ضيف ويدجت Termux:Widget على الشاشة واختار Shoozy."
echo "4) خلي بطارية Termux على عدم التقييد من إعدادات الموبايل."
