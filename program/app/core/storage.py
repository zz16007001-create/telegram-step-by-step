"""تخزين مشترك واحد: كتابة ذرية وJSON — تستخدمه كل الوحدات ولا يُعاد كتابته."""
import copy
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
        self._cache = None
        self._stamp = None

    def _load_locked(self):
        """يقرأ الملف مرة ويحتفظ به ما دام لم يتغير على القرص.

        بصمة الحجم ووقت التعديل تكشف أي كتابة خارجية، والنسخة
        المرجعة منفصلة فلا تعديلات العرض تلوث الذاكرة.
        """
        try:
            st = self.path.stat()
            stamp = (st.st_mtime_ns, st.st_size)
        except OSError:
            stamp = None
        if stamp is not None and stamp == self._stamp:
            return copy.deepcopy(self._cache)
        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            value = copy.deepcopy(self.default)
            stamp = None
        self._cache = copy.deepcopy(value)
        self._stamp = stamp
        return value

    def read(self):
        with self._lock:
            return self._load_locked()

    def peek(self):
        """النسخة الداخلية للقراءة فقط بلا نسخ عميق — للملفات الكبيرة
        (كاش الموديلات) اللي نسخها مع كل صفحة كان بيهنج التنقل.
        المتصل لا يعدل ما رجع أبدًا؛ ينسخ العنصر اللي هيعدله بس."""
        with self._lock:
            self._load_locked()
            return self._cache

    def write(self, value):
        with self._lock:
            atomic_write(self.path, json.dumps(value, ensure_ascii=False))
            self._cache = copy.deepcopy(value)
            try:
                st = self.path.stat()
                self._stamp = (st.st_mtime_ns, st.st_size)
            except OSError:
                self._stamp = None

    def update(self, fn):
        """يقرأ ويعدّل ويكتب تحت قفل واحد ويرجع القيمة الجديدة."""
        with self._lock:
            value = fn(self._load_locked())
            atomic_write(self.path, json.dumps(value, ensure_ascii=False))
            self._cache = copy.deepcopy(value)
            try:
                st = self.path.stat()
                self._stamp = (st.st_mtime_ns, st.st_size)
            except OSError:
                self._stamp = None
            return copy.deepcopy(value)
