"""خدمة الموديلات: تحديث القنوات بتقدم ووقف، كاش، ضم/فك، أسعار الموقع.

كل حالة صاحب البرنامج في data/ عبر مكتبة التخزين المشتركة، فتبقى
بعد أي تحديث للبرنامج: الإعدادات، أسعار الموقع، الضم، وكاش الموديلات.
"""
import threading
import time

from app.config import DATA, DEFAULT_SETTINGS, MAX_REFRESH_DAYS
from app.core.storage import JsonStore
from app.rules.engine import load_rules

SETTINGS = JsonStore(DATA / "settings.json", DEFAULT_SETTINGS)
STATE = JsonStore(DATA / "state.json", {"site_prices": {}, "merges": []})
CACHE = JsonStore(DATA / "catalog.json", {})


def clamp_days(value):
    try:
        return max(1, min(MAX_REFRESH_DAYS, int(value)))
    except (TypeError, ValueError):
        return DEFAULT_SETTINGS["refresh_days"]


def settings():
    # الإعدادات المحفوظة كلها تبقى كما هي (ومنها models_per_channel
    # القديمة إن وجدت) لكنها لا تحكم؛ الحكم لعدد الأيام فقط.
    merged = dict(DEFAULT_SETTINGS)
    merged.update(SETTINGS.read() or {})
    merged["refresh_days"] = clamp_days(merged.get("refresh_days"))
    return merged


def save_settings(values):
    current = settings()
    if "refresh_days" in values:
        current["refresh_days"] = clamp_days(values["refresh_days"])
    SETTINGS.write(current)
    return current


class RefreshJob:
    """تحديث قنوات مختارة أو الكل في الخلفية، بتقدم وزر وقف."""

    def __init__(self, fetcher=None):
        self._fetcher = fetcher
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None
        self.progress = {"state": "idle", "done": 0, "total": 0,
                         "current": "", "errors": []}

    def _fetch(self, channel_id, days):
        if self._fetcher is not None:
            return self._fetcher(channel_id, days)
        from app.telegram.reader import fetch_models
        return fetch_models(channel_id, days)

    def start(self, channel_ids, days=None):
        with self._lock:
            if self._thread and self._thread.is_alive():
                return False
            self._stop.clear()
            days = clamp_days(settings()["refresh_days"] if days is None else days)
            self.progress = {"state": "running", "done": 0,
                             "total": len(channel_ids), "current": "",
                             "errors": [], "days": days}
            self._thread = threading.Thread(
                target=self._run, args=(list(channel_ids), days), daemon=True)
            self._thread.start()
            return True

    def stop(self):
        self._stop.set()

    def acknowledge(self):
        """بعد عرض نتيجة تحديث منتهي مرة واحدة ترجع الحالة idle،
        فلا تعيد الصفحة التحميل في حلقة عند كل فتح."""
        with self._lock:
            if self.progress["state"] in ("done", "stopped"):
                self.progress = {"state": "idle", "done": 0, "total": 0,
                                 "current": "", "errors": []}
                return True
            return False

    def _run(self, channel_ids, days):
        _, channels = load_rules()
        for cid in channel_ids:
            if self._stop.is_set():
                self.progress["state"] = "stopped"
                return
            ch = channels.get(int(cid))
            self.progress["current"] = ch.name if ch else str(cid)
            try:
                _, models = self._fetch(int(cid), days)
                CACHE.update(lambda cur, cid=str(cid), models=models: {
                    **cur, cid: {"updated_at": int(time.time()),
                                 "models": models}})
            except Exception as e:  # قناة فاشلة لا توقف الباقي
                self.progress["errors"].append(
                    {"channel": self.progress["current"], "error": str(e)})
            self.progress["done"] += 1
        self.progress["state"] = "done"
        self.progress["current"] = ""


JOB = RefreshJob()


def cached_models(folder=None, channel_id=None):
    """موديلات الكاش: قناة واحدة للمعاينة، أو الكل/فولدر لصفحة الموديلات."""
    cache = CACHE.read()
    out = []
    for cid, entry in cache.items():
        if channel_id is not None and int(cid) != int(channel_id):
            continue
        for model in entry.get("models", []):
            if folder and model.get("folder") != folder:
                continue
            out.append(model)
    out.sort(key=lambda m: m.get("date") or "", reverse=True)
    return out


def channel_updated_at(channel_id):
    entry = CACHE.read().get(str(channel_id)) or {}
    return entry.get("updated_at")


# ---------- أسعار الموقع والضم ----------

def site_prices():
    return STATE.read().get("site_prices", {})


def save_site_prices(prices):
    def fn(state):
        state.setdefault("site_prices", {}).update(
            {k: v for k, v in prices.items() if str(v).strip() != ""})
        for k, v in prices.items():
            if str(v).strip() == "":
                state["site_prices"].pop(k, None)
        return state
    return STATE.update(fn)


def merges():
    return STATE.read().get("merges", [])


def merge_models(keys, price=None):
    """يضم موديلات محددة في موديل واحد. السعر يختاره هو لو اختلف."""
    keys = [k for k in dict.fromkeys(keys) if k]
    if len(keys) < 2:
        raise ValueError("علّم على موديلين على الأقل للضم")
    merge = {"id": f"merge_{int(time.time() * 1000)}", "keys": keys,
             "price": price}
    STATE.update(lambda s: {**s, "merges": s.get("merges", []) + [merge]})
    return merge


def unmerge(merge_id):
    before = merges()
    after = [m for m in before if m["id"] != merge_id]
    if len(after) == len(before):
        return False
    STATE.update(lambda s: {**s, "merges": after})
    return True


def apply_merges(models):
    """يطبّق الضم على قائمة معروضة: المضموم كارت واحد بصوره كلها."""
    by_key = {m["key"]: m for m in models}
    consumed, out = set(), []
    for merge in merges():
        members = [by_key[k] for k in merge["keys"] if k in by_key]
        if len(members) < 2:
            continue
        first = dict(members[0])
        first["merged_id"] = merge["id"]
        first["merged_keys"] = [m["key"] for m in members]
        first["photo_msg_ids"] = [pid for m in members
                                  for pid in m.get("photo_msg_ids", [])]
        first["thumb_files"] = [m["thumb_file"] for m in members
                                if m.get("thumb_file")]
        if merge.get("price"):
            first["display"] = [str(merge["price"])]
        out.append(first)
        consumed.update(first["merged_keys"])
    out.extend(m for m in models if m["key"] not in consumed)
    out.sort(key=lambda m: m.get("date") or "", reverse=True)
    return out
