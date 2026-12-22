"""تخزين مشترك واحد: كتابة ذرية وJSON — تستخدمه كل الوحدات ولا يُعاد كتابته."""
import json
import os
import tempfile
import threading
from pathlib import Path


def atomic_write(path, data, mode=0o600):
    """يكتب bytes/str ذريًا: ملف مؤقت ثم استبدال، فلا ملف نصف مكتوب أبدًا."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode("utf-8")
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
        os.chmod(path, mode)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


class JsonStore:
    """ملف JSON واحد بقفل وكتابة ذرية، مع قيمة افتراضية عند الغياب/التلف."""

    def __init__(self, path, default):
        self.path = Path(path)
        self.default = default
        self._lock = threading.Lock()

    def read(self):
        with self._lock:
            try:
                return json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return json.loads(json.dumps(self.default))

    def write(self, value):
        with self._lock:
            atomic_write(self.path, json.dumps(value, ensure_ascii=False))

    def update(self, fn):
        """يقرأ ويعدّل ويكتب تحت قفل واحد ويرجع القيمة الجديدة."""
        with self._lock:
            try:
                value = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                value = json.loads(json.dumps(self.default))
            value = fn(value)
            atomic_write(self.path, json.dumps(value, ensure_ascii=False))
            return value
