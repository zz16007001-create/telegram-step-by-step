"""تحديث البرنامج من داخله: فحص بيان موقّع، تنزيل، تحقق، تبديل، رجوع.

لا ملفات تُنزَّل يدويًا ولا أوامر ترمكس بعد أول تثبيت. data/ (جلسة
تيليجرام والمفاتيح والإعدادات والقواعد المضافة) لا تُمس أبدًا، وعند
أي فشل يبقى البرنامج الحالي كما هو أو يُسترجع من النسخة الاحتياطية.
"""
import hashlib
import io
import json
import os
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

from app.config import BASE, UPDATE_MANIFEST_URL, UPDATE_PUBLIC_KEY_HEX, VERSION
from app.core import signing

# ما يُستبدل عند التحديث — data/ ليست هنا عمدًا.
REPLACE = ("app", "termux", "telegram-channel-rules.json", "README-AR.md",
           "VERSION")
REQUIRED = ("VERSION", "telegram-channel-rules.json", "app/main.py",
            "app/config.py", "termux/run.sh", "termux/open.sh")


def _fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "rules-tester"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _version_tuple(v):
    parts = []
    for piece in str(v).split("."):
        digits = "".join(c for c in piece if c.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def check(manifest_url=UPDATE_MANIFEST_URL, fetch=_fetch):
    """يرجع بيان التحديث إن كان أحدث وموقّعًا صحيحًا، وإلا None مع السبب."""
    try:
        manifest = json.loads(fetch(manifest_url).decode("utf-8"))
    except Exception as e:
        return None, f"تعذر الوصول لمصدر التحديث: {e}"
    signature = manifest.pop("signature", "")
    canonical = json.dumps(manifest, sort_keys=True,
                           ensure_ascii=False).encode("utf-8")
    try:
        ok = signing.verify(bytes.fromhex(UPDATE_PUBLIC_KEY_HEX), canonical,
                            bytes.fromhex(signature))
    except ValueError:
        ok = False
    if not ok:
        return None, "توقيع التحديث غير صحيح — لم يُنزَّل شيء"
    if _version_tuple(manifest.get("version", "0")) <= _version_tuple(VERSION):
        return None, f"أنت على أحدث نسخة ({VERSION})"
    return manifest, ""


def apply_update(manifest, base=BASE, fetch=_fetch):
    """ينزّل الحزمة ويتحقق ويبدّل مع نسخة احتياطية ورجوع عند الفشل."""
    base = Path(base)
    if manifest.get("files"):  # نشر بملفات مصدر: كل ملف ببصمته في البيان الموقّع
        stage = base / ".update-stage"
        shutil.rmtree(stage, ignore_errors=True)
        stage.mkdir(parents=True)
        try:
            for entry in manifest["files"]:
                rel = entry["path"]
                target = (stage / rel).resolve()
                if not str(target).startswith(str(stage.resolve())):
                    raise ValueError("مسار غير آمن — لم يتغير شيء")
                blob = fetch(manifest["base_url"] + "/" + rel, timeout=120)
                if hashlib.sha256(blob).hexdigest() != entry.get("sha256"):
                    raise ValueError("بصمة ملف غير مطابقة — لم يتغير شيء")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(blob)
            if not all((stage / req).exists() for req in REQUIRED):
                raise ValueError("تحديث ناقص — لم يتغير شيء")
        except Exception:
            shutil.rmtree(stage, ignore_errors=True)
            raise
        return _swap(stage, base, manifest)
    blob = fetch(manifest["url"], timeout=120)
    if hashlib.sha256(blob).hexdigest() != manifest.get("sha256"):
        raise ValueError("بصمة الحزمة غير مطابقة — لم يتغير شيء")
    stage = base / ".update-stage"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        for name in zf.namelist():
            target = (stage / name).resolve()
            if not str(target).startswith(str(stage.resolve())):
                raise ValueError("حزمة غير آمنة — لم يتغير شيء")
        zf.extractall(stage)
    roots = [stage] + [p for p in stage.iterdir() if p.is_dir()]
    src = next((r for r in roots
                if all((r / req).exists() for req in REQUIRED)), None)
    if src is None:
        shutil.rmtree(stage, ignore_errors=True)
        raise ValueError("حزمة ناقصة — لم يتغير شيء")
    return _swap(src, base, manifest, stage=stage)


def _swap(src, base, manifest, stage=None):
    stage = stage or src
    backup = base / ".update-backup"
    shutil.rmtree(backup, ignore_errors=True)
    backup.mkdir()
    try:
        for name in REPLACE:
            current = base / name
            if current.exists():
                shutil.move(str(current), str(backup / name))
        for name in REPLACE:
            incoming = src / name
            if incoming.exists():
                shutil.move(str(incoming), str(base / name))
    except Exception:
        for name in REPLACE:  # رجوع كامل
            shutil.rmtree(base / name, ignore_errors=True)
            if (base / name).exists():
                (base / name).unlink()
            saved = backup / name
            if saved.exists():
                shutil.move(str(saved), str(base / name))
        raise
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    shutil.rmtree(backup, ignore_errors=True)
    return manifest["version"]


def restart():
    """يعيد تشغيل البرنامج بالنسخة الجديدة، والجلسة والإعدادات ثابتة."""
    os.execv(sys.executable, [sys.executable, "-u", "-m", "app.main"])
