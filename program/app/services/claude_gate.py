"""بوابة الاتصال بم Muse: كلمة سر صاحب البرنامج تفتح وتقفل.

كلمة السر وكود الاستعادة لا يُحفظان صريحين أبدًا: بصمة مملحة
مبطأة (pbkdf2) في data/ بس، فالتحديث ما يمسهمش. أول مرة يعمل
كلمة سر ويظهر له كود استعادة مرة واحدة يحفظه؛ نسي كلمة السر
يدخل الكود ويعمل جديدة من غير إيميل ولا ربط خارجي. الاتصال
مقفول افتراضيًا، والشغل اليدوي شغال دايمًا بصرف النظر عنه.
"""
import hashlib
import secrets
import time

from app.config import DATA
from app.core.storage import JsonStore

_store = JsonStore(DATA / "claude-gate.json", {})
_ITER = 200_000


def _hash(secret, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", str(secret).encode("utf-8"),
        bytes.fromhex(salt), _ITER).hex()


def _new_secret_record(secret):
    salt = secrets.token_hex(16)
    return {"salt": salt, "hash": _hash(secret, salt)}


def _check(record, secret):
    if not record or not secret:
        return False
    return secrets.compare_digest(_hash(secret, record["salt"]),
                                  record["hash"])


def _new_recovery_code():
    raw = secrets.token_hex(6).upper()  # 12 حرفًا
    return f"{raw[:4]}-{raw[4:8]}-{raw[8:]}"


def _norm_code(code):
    return "".join(str(code or "").split()).replace("-", "").upper()


def state():
    """حالة البوابة للعرض: هل فيه كلمة سر، وهل الاتصال مفتوح."""
    data = _store.read()
    return {"has_password": bool(data.get("password")),
            "connected": bool(data.get("connected")),
            "connected_at": data.get("connected_at")}


def is_connected():
    return bool(_store.read().get("connected"))


def setup(password, confirm):
    """أول مرة: كلمة سر جديدة + كود استعادة يظهر مرة واحدة."""
    if _store.read().get("password"):
        raise ValueError("كلمة السر موجودة أصلًا — استخدم نسيت كلمة السر لو نسيتها")
    password = str(password or "")
    if len(password) < 4:
        raise ValueError("كلمة السر قصيرة — 4 حروف أو أرقام على الأقل")
    if password != str(confirm or ""):
        raise ValueError("كلمة السر والتأكيد مش زي بعض")
    code = _new_recovery_code()
    _store.write({"password": _new_secret_record(password),
                  "recovery": _new_secret_record(_norm_code(code)),
                  "connected": False, "connected_at": None})
    return code


def connect(password):
    data = _store.read()
    if not data.get("password"):
        raise ValueError("اعمل كلمة سر الأول")
    if not _check(data["password"], password):
        raise ValueError("كلمة السر غلط — الاتصال ما تمش")
    data["connected"] = True
    data["connected_at"] = int(time.time())
    _store.write(data)


def disconnect():
    data = _store.read()
    data["connected"] = False
    data["connected_at"] = None
    _store.write(data)


def reset_with_recovery(code, new_password, confirm):
    """نسيت كلمة السر: كود الاستعادة يعمل كلمة جديدة وكودًا جديدًا."""
    data = _store.read()
    if not data.get("recovery"):
        raise ValueError("مفيش كود استعادة محفوظ")
    if not _check(data["recovery"], _norm_code(code)):
        raise ValueError("كود الاستعادة غلط")
    new_password = str(new_password or "")
    if len(new_password) < 4:
        raise ValueError("كلمة السر قصيرة — 4 حروف أو أرقام على الأقل")
    if new_password != str(confirm or ""):
        raise ValueError("كلمة السر والتأكيد مش زي بعض")
    new_code = _new_recovery_code()
    data["password"] = _new_secret_record(new_password)
    data["recovery"] = _new_secret_record(_norm_code(new_code))
    data["connected"] = False
    data["connected_at"] = None
    _store.write(data)
    return new_code


def change_password(current, new_password, confirm):
    data = _store.read()
    if not _check(data.get("password"), current):
        raise ValueError("كلمة السر الحالية غلط")
    new_password = str(new_password or "")
    if len(new_password) < 4:
        raise ValueError("كلمة السر قصيرة — 4 حروف أو أرقام على الأقل")
    if new_password != str(confirm or ""):
        raise ValueError("كلمة السر والتأكيد مش زي بعض")
    data["password"] = _new_secret_record(new_password)
    _store.write(data)
