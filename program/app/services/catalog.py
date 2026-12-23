"""خدمة الموديلات: تحديث القنوات بتقدم ووقف، كاش، ضم/فك، أسعار الموقع.

كل حالة صاحب البرنامج في data/ عبر مكتبة التخزين المشتركة، فتبقى
بعد أي تحديث للبرنامج: الإعدادات، أسعار الموقع، الضم، وكاش الموديلات.
"""
import re
import threading
import time

from app.config import DATA, DEFAULT_SETTINGS, MAX_REFRESH_DAYS
from app.core.storage import JsonStore
from app.rules.engine import load_rules, normalize_gold

SETTINGS = JsonStore(DATA / "settings.json", DEFAULT_SETTINGS)
STATE = JsonStore(DATA / "state.json",
                  {"site_prices": {}, "merges": [], "ignored_texts": [],
                   "digest_cleared_keys": []})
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
    for field in ("gemini_key", "light_model", "strong_model",
                  "backup_key", "backup_model",
                  "cf_account_id", "cf_token", "cf_model",
                  "site_admin_email", "site_admin_password"):
        if field in values and str(values[field]).strip():
            current[field] = str(values[field]).strip()
    SETTINGS.write(current)
    return current


def last_updated_at():
    times = [e.get("updated_at") or 0 for e in CACHE.read().values()]
    return max(times) if times else None


class RefreshJob:
    """تحديث قنوات مختارة أو الكل في الخلفية، بتقدم وزر وقف."""

    def __init__(self, fetcher=None):
        self._fetcher = fetcher
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None
        self.progress = {"state": "idle", "done": 0, "total": 0,
                         "current": "", "errors": [],
                         "last_update": last_updated_at()}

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
                                 "current": "", "errors": [],
                                 "last_update": last_updated_at()}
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
            self.progress["last_update"] = last_updated_at()
        self.progress["state"] = "done"
        self.progress["current"] = ""


JOB = RefreshJob()


# ---------- نصوص متجاهلة باختيار صاحب البرنامج ----------

def normalize_ignored_text(text):
    """صورة موحدة للنص المتجاهل: بلا تشكيل أو رموز أو فراغات زائدة،
    فيُتجاهل النص نفسه ولو اختلفت الزخرفة حوله."""
    t = normalize_gold(text or "")
    t = re.sub(r"[^\w\s]", " ", t, flags=re.UNICODE)
    return re.sub(r"\s+", " ", t).strip()


def ignored_texts():
    return STATE.read().get("ignored_texts", [])


def ignore_model_text(model):
    """يسجل نص التاجر متجاهلًا عند قناته وحدها، فلا يظهر بعد كده."""
    text = (model.get("caption") or "").strip()
    normalized = normalize_ignored_text(text)
    if not normalized:
        raise ValueError("الموديل بلا نص تاجر يمكن تجاهله")
    channel_id = int(model["channel_id"])
    existing = [e for e in ignored_texts()
                if int(e["channel_id"]) == channel_id
                and e.get("normalized") == normalized]
    if existing:
        return existing[0]
    entry = {"id": f"ignore_{int(time.time() * 1000)}",
             "channel_id": channel_id,
             "channel_name": model.get("channel_name") or "",
             "text": text, "normalized": normalized}
    STATE.update(lambda s: {**s, "ignored_texts":
                            s.get("ignored_texts", []) + [entry]})
    return entry


def unignore_text(entry_id):
    before = ignored_texts()
    after = [e for e in before if e["id"] != entry_id]
    if len(after) == len(before):
        return False
    STATE.update(lambda s: {**s, "ignored_texts": after})
    return True


def _is_ignored(model, ignored):
    return (int(model.get("channel_id") or 0),
            normalize_ignored_text(model.get("caption"))) in ignored


def model_by_key(key):
    """موديل من الكاش الخام بمفتاحه، حتى لو كان نصه متجاهلًا."""
    for entry in CACHE.read().values():
        for model in entry.get("models", []):
            if model.get("key") == key:
                return model
    return None


def cached_models(folder=None, channel_id=None):
    """موديلات الكاش: قناة واحدة للمعاينة، أو الكل/فولدر لصفحة الموديلات.
    النصوص اللي علّم عليها صاحب البرنامج للتجاهل لا تظهر."""
    cache = CACHE.read()
    ignored = {(int(e["channel_id"]), e.get("normalized"))
               for e in ignored_texts()}
    out = []
    for cid, entry in cache.items():
        if channel_id is not None and int(cid) != int(channel_id):
            continue
        for model in entry.get("models", []):
            if folder and model.get("folder") != folder:
                continue
            if _is_ignored(model, ignored):
                continue
            out.append(model)
    out.sort(key=lambda m: m.get("date") or "", reverse=True)
    return out


def digest_models(folder=None):
    """موديلات digest: اللي اتفضى بخلصت ما يظهرش تاني فيها،
    والمعاينة تفضل شايفاه من الكاش نفسه."""
    cleared = set(STATE.read().get("digest_cleared_keys", []))
    return [m for m in cached_models(folder=folder)
            if m["key"] not in cleared]


def clear_digest():
    """خلصت في digest يفضي الصفحة استعدادًا للدفعة اللي بعدها."""
    keys = [m["key"] for m in cached_models()]
    STATE.update(lambda s: {**s, "digest_cleared_keys": sorted(
        set(s.get("digest_cleared_keys", [])) | set(keys))})
    return len(keys)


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
    """يضم موديلات دهب محددة في موديل واحد. السعر يختاره هو لو اختلف.
    الضم للدهب فقط بقرار صاحب البرنامج؛ الشنط والأحذية لا تُضم."""
    keys = [k for k in dict.fromkeys(keys) if k]
    if len(keys) < 2:
        raise ValueError("علّم على موديلين على الأقل للضم")
    for key in keys:
        model = model_by_key(key)
        if model is None or model.get("folder") != "دهب":
            raise ValueError("الضم لموديلات الدهب فقط")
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
