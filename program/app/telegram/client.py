"""عميل تيليجرام لبرنامج اختبار القواعد — قراءة فقط، جلسة مستقلة.

نفس نمط shoozy-simple: المفاتيح من بيئة الهاتف أو data/secrets.env
(صلاحية 600) فقط، لا تُكتب في الكود أبدًا. الجلسة ملف مستقل
data/rules_tester.session بجانب برامجه الحالية دون لمس جلساتها.
تسجيل الدخول مرة واحدة على الهاتف: python3 -m app.telegram.reader login
"""
import getpass
import os

from app.config import DATA

DATA.mkdir(parents=True, exist_ok=True)
SECRETS = DATA / "secrets.env"
SESSION = str(DATA / "rules_tester")
KEYS = ("TG_API_ID", "TG_API_HASH", "TG_PHONE")


def _load():
    vals = {}
    if SECRETS.exists():
        for line in SECRETS.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                vals[k.strip()] = v.strip()
    for k in KEYS:
        if os.environ.get(k):
            vals[k] = os.environ[k]
    return vals


def _save(vals):
    SECRETS.write_text("".join(f"{k}={vals[k]}\n" for k in KEYS if vals.get(k)),
                       encoding="utf-8")
    os.chmod(SECRETS, 0o600)


def get_client(interactive=False):
    from telethon import TelegramClient
    vals = _load()
    if interactive:
        if not vals.get("TG_API_ID"):
            vals["TG_API_ID"] = input("TG_API_ID: ").strip()
        if not vals.get("TG_API_HASH"):
            vals["TG_API_HASH"] = getpass.getpass("TG_API_HASH: ").strip()
        if not vals.get("TG_PHONE"):
            vals["TG_PHONE"] = input("رقم الهاتف (+20...): ").strip()
        _save(vals)
    if not vals.get("TG_API_ID") or not vals.get("TG_API_HASH"):
        raise SystemExit("شغّل أولًا: python3 -m app.telegram.reader login")
    return TelegramClient(SESSION, int(vals["TG_API_ID"]), vals["TG_API_HASH"],
                          device_model="Samsung", system_version="Android",
                          app_version="Telegram", lang_code="ar",
                          receive_updates=False)


async def login():
    client = get_client(interactive=True)
    vals = _load()
    await client.connect()
    try:
        if not await client.is_user_authorized():
            await client.send_code_request(vals["TG_PHONE"])
            code = input("كود تيليجرام: ").strip()
            try:
                await client.sign_in(vals["TG_PHONE"], code)
            except Exception as e:
                if "SessionPasswordNeeded" in type(e).__name__:
                    await client.sign_in(password=getpass.getpass("كلمة سر التحقق بخطوتين: "))
                else:
                    raise
        me = await client.get_me()
        print("تم تسجيل الدخول:", getattr(me, "first_name", ""),
              "الهاتف ينتهي بـ", str(getattr(me, "phone", ""))[-2:])
    finally:
        await client.disconnect()
