"""دخول الواجهة: رابط مرة واحدة يزرع كوكي جهاز ثابتًا في data/.

الجلسة تبقى بعد التحديث وإعادة التشغيل فلا يُطلب رابط دخول تاني.
"""
import hashlib
import secrets
import time
from pathlib import Path

from app.config import DATA, PORT
from app.core.storage import atomic_write

COOKIE = "rules_tester_auth"
COOKIE_MAX_AGE = 400 * 24 * 3600


class LoginState:
    """رابط دخول مرة واحدة يزرع كوكي جهاز ثابتًا؛ الجلسات بصمات في data/."""

    def __init__(self, data_dir=DATA, port=PORT):
        self.dir = Path(data_dir)
        self.port = int(port)
        self._code_hash = None
        self.link = ""
        self._new_code()

    def _new_code(self):
        code = secrets.token_urlsafe(32)
        self._code_hash = hashlib.sha256(code.encode()).hexdigest()
        self.link = f"http://127.0.0.1:{self.port}/login?code={code}"
        try:
            atomic_write(self.dir / "login-link.txt", self.link + "\n")
        except Exception:
            pass
        return self.link

    def _sessions(self):
        p = self.dir / "ui-cookie.txt"
        if p.is_symlink() or not p.is_file():
            return []
        out = []
        for line in p.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) == 2:
                try:
                    if int(parts[1]) >= time.time():
                        out.append((parts[0], int(parts[1])))
                except ValueError:
                    continue
        return out

    def try_login(self, code):
        if not code:
            return None
        digest = hashlib.sha256(str(code).encode()).hexdigest()
        if not secrets.compare_digest(digest, self._code_hash):
            return None
        cookie = secrets.token_urlsafe(32)
        sessions = self._sessions()
        sessions.append((hashlib.sha256(cookie.encode()).hexdigest(),
                         int(time.time()) + COOKIE_MAX_AGE))
        atomic_write(self.dir / "ui-cookie.txt",
                           "".join(f"{h} {e}\n" for h, e in sessions[-16:]))
        self._new_code()  # الكود المستعمل يموت، والجلسة تبقى ثابتة
        return cookie

    def cookie_valid(self, cookie):
        if not cookie:
            return False
        digest = hashlib.sha256(str(cookie).encode()).hexdigest()
        return any(secrets.compare_digest(digest, h) for h, _ in self._sessions())

    def csrf_token(self):
        p = self.dir / "ui-token.txt"
        if p.is_file() and not p.is_symlink():
            tok = p.read_text(encoding="utf-8").strip()
            if len(tok) >= 24:
                return tok
        tok = secrets.token_urlsafe(32)
        atomic_write(p, tok)
        return tok


