"""إعدادات البرنامج ومساراته — مصدر واحد لكل الوحدات.

بيانات المستخدم كلها في data/ (جلسة تيليجرام، المفاتيح، الإعدادات،
قواعده المضافة، الكاش، الدمج، أسعار الموقع) ولا تُمس عند أي تحديث.
"""
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
THUMBS = DATA / "thumbs"
RULES_PATH = BASE / "telegram-channel-rules.json"
VERSION = (BASE / "VERSION").read_text(encoding="utf-8").strip() \
    if (BASE / "VERSION").exists() else "0.0.0"

PORT = 8777
FOLDERS = ("احذية", "شنط", "دهب")

# مصدر التحديث داخل البرنامج: بيان موقّع + حزمة، يُنشران في هذا المستودع.
UPDATE_MANIFEST_URL = (
    "https://raw.githubusercontent.com/zz16007001-create/"
    "telegram-step-by-step/main/update.json")
# المفتاح العام للتحقق من توقيع التحديثات (المقابل الخاص عند صاحب البرنامج فقط).
UPDATE_PUBLIC_KEY_HEX = "abb340088bbe7ec35269b7ca329ca118aeec885a5749126089d34797376904a4"

# الحكم بعدد أيام التحديث فقط. أي models_per_channel محفوظة من إصدار
# أقدم تبقى في ملف الإعدادات كما هي ولا تحكم في أي جلب.
DEFAULT_SETTINGS = {"refresh_days": 1}
MAX_REFRESH_DAYS = 30
