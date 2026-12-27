"""التشغيل التلقائي والزرار اليدوي على الهاتف.

أول ما البرنامج يشتغل بعد التحديث، بيجهز لوحده ملف إقلاع
Termux:Boot واختصار Termux:Widget، فمش محتاج أوامر يدوية للتجهيز.
اللي على صاحب الهاتف مرة واحدة بس: تثبيت الإضافتين من نفس مصدر
Termux، وفتح Termux:Boot مرة، وإضافة الويدجت للشاشة.
"""
import os
from pathlib import Path

from app.config import BASE


def _is_termux():
    return bool(os.environ.get("TERMUX_VERSION")
                or "com.termux" in os.environ.get("PREFIX", ""))


def ensure_autostart(home=None, base=BASE, force=False):
    """يكتب ملفات الإقلاع والاختصار إن كانت ناقصة أو قديمة.

    يرجع حالة كل ملف، ولا يلمس بيانات البرنامج ولا إعداداته.
    """
    if not force and not _is_termux():
        return {"termux": False, "boot": False, "widget": False}
    home = Path(home or Path.home())
    base = Path(base)
    boot = home / ".termux" / "boot" / "shoozy-autostart.sh"
    task = home / ".shortcuts" / "tasks" / "Shoozy"
    icon = home / ".shortcuts" / "icons" / "Shoozy.png"
    files = {
        boot: ("#!/data/data/com.termux/files/usr/bin/bash\n"
               "command -v termux-wake-lock >/dev/null 2>&1 && termux-wake-lock\n"
               f'rm -f "{base}/data/stop.requested"\n'
               f'nohup bash "{base}/termux/supervisor.sh" '
               f'>> "{base}/data/supervisor.log" 2>&1 &\n'),
        task: ("#!/data/data/com.termux/files/usr/bin/bash\n"
               f'exec bash "{base}/termux/start.sh"\n'),
    }
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            path.write_text(content, encoding="utf-8")
        path.chmod(0o755)
    if not icon.is_file():
        # الأيقونة بتترسم على الهاتف نفسه، فمفيش ملف ثنائي في التحديث.
        try:
            from PIL import Image, ImageDraw
            img = Image.new("RGB", (512, 512), (40, 80, 69))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([56, 56, 456, 456], 96, fill=(63, 120, 105))
            d.rounded_rectangle([146, 206, 366, 396], 36, fill=(242, 182, 54))
            d.arc([196, 116, 316, 256], 180, 360, fill=(242, 182, 54), width=26)
            d.ellipse([236, 276, 276, 316], fill=(40, 80, 69))
            icon.parent.mkdir(parents=True, exist_ok=True)
            img.save(icon)
        except Exception:
            pass
    return {"termux": True, "boot": boot.is_file(), "widget": task.is_file()}


def autostart_status(home=None):
    home = Path(home or Path.home())
    return {
        "boot": (home / ".termux" / "boot" / "shoozy-autostart.sh").is_file(),
        "widget": (home / ".shortcuts" / "tasks" / "Shoozy").is_file(),
    }
