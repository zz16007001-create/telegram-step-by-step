"""خدمة الموديلات: معاينة وdigest منفصلين تمامًا، ضم/فك، أسعار الموقع.

المعاينة كاشها catalog.json وتتحدث يدويًا بعدد أيام. وdigest دفعات
بمواعيدها 10 صباحًا و4 عصرًا بتوقيت القاهرة، كل دفعة نطاقها من
الميعاد اللي قبلها لميعادها، وكاشها digest.json وحده؛ تحديث قناة
من المعاينة لا يدخل digest أبدًا. كل حالة صاحب البرنامج في data/
عبر مكتبة التخزين المشتركة، فتبقى بعد أي تحديث للبرنامج.
"""
import re
import threading
import time
from datetime import datetime, time as day_time, timedelta, timezone
from zoneinfo import ZoneInfo

from app.config import DATA, DEFAULT_SETTINGS, MAX_REFRESH_DAYS
from app.core.storage import JsonStore
from app.rules.engine import load_rules, normalize_gold

SETTINGS = JsonStore(DATA / "settings.json", DEFAULT_SETTINGS)
STATE = JsonStore(DATA / "state.json",
                  {"site_prices": {}, "merges": [], "ignored_texts": [],
                   "digest_cleared_keys": [], "preview_filter": {}})
CACHE = JsonStore(DATA / "catalog.json", {})  # المعاينة فقط
DIGEST = JsonStore(DATA / "digest.json",
                   {"batches": [], "last_boundary": None})
CAIRO = ZoneInfo("Africa/Cairo")
DIGEST_HOURS = (10, 16)  # 10 صباحًا و4 عصرًا بتوقيت القاهرة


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


def channel_updated_at():
    """آخر تحديث كل قناة في المعاينة لوحده، يظهر جنب اسمها."""
    return {int(cid): e.get("updated_at")
            for cid, e in CACHE.read().items()
            if str(cid).isdigit() and e.get("updated_at")}


class RefreshJob:
    """تحديث في الخلفية بتقدم وزر وقف، لوجهة واحدة لا تختلط بغيرها:
    معاينة بعدد أيام إلى كاش المعاينة، أو دفعة digest بنطاقها الزمني
    إلى كاش الدفعات. مهمة واحدة في المرة فلا تزاحم جلسة تيليجرام."""

    def __init__(self, fetcher=None, digest_fetcher=None):
        self._fetcher = fetcher
        self._digest_fetcher = digest_fetcher
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None
        self.progress = {"state": "idle", "done": 0, "total": 0,
                         "current": "", "errors": [], "kind": "",
                         "last_update": last_updated_at()}

    def _fetch_preview(self, channel_id, days):
        if self._fetcher is not None:
            return self._fetcher(channel_id, days)
        from app.telegram.reader import fetch_models
        return fetch_models(channel_id, days)

    def _fetch_digest(self, channel_id, since, until):
        if self._digest_fetcher is not None:
            return self._digest_fetcher(channel_id, since, until)
        if self._fetcher is not None:
            return self._fetcher(channel_id, since, until)
        from app.telegram.reader import fetch_window
        return fetch_window(channel_id, since, until)

    def _begin(self, kind, total, target, batch_id=None):
        with self._lock:
            if self._thread and self._thread.is_alive():
                return False
            self._stop.clear()
            self.progress = {"state": "running", "done": 0, "total": total,
                             "current": "", "errors": [], "kind": kind,
                             "batch_id": batch_id,
                             "last_update": last_updated_at()}
            self._thread = threading.Thread(target=target, daemon=True)
            self._thread.start()
            return True

    def start(self, channel_ids, days=None):
        """تحديث معاينة يدوي: قنوات مختارة أو الكل، بعدد أيام."""
        days = clamp_days(settings()["refresh_days"] if days is None else days)
        ids = list(channel_ids)
        return self._begin("preview", len(ids),
                           lambda: self._run_preview(ids, days))

    def start_digest(self, batch):
        """جلب دفعة digest واحدة: كل القنوات، نطاق الدفعة فقط."""
        _, channels = load_rules()
        ids = list(channels)
        return self._begin("digest", len(ids),
                           lambda: self._run_digest(batch, ids),
                           batch_id=batch["id"])

    def stop(self):
        self._stop.set()

    def acknowledge(self):
        """بعد عرض نتيجة تحديث منتهي مرة واحدة ترجع الحالة idle،
        فلا تعيد الصفحة التحميل في حلقة عند كل فتح."""
        with self._lock:
            if self.progress["state"] in ("done", "stopped"):
                self.progress = {"state": "idle", "done": 0, "total": 0,
                                 "current": "", "errors": [], "kind": "",
                                 "last_update": last_updated_at()}
                return True
            return False

    def _run_preview(self, channel_ids, days):
        _, channels = load_rules()
        for cid in channel_ids:
            if self._stop.is_set():
                self.progress["state"] = "stopped"
                return
            ch = channels.get(int(cid))
            self.progress["current"] = ch.name if ch else str(cid)
            try:
                _, models = self._fetch_preview(int(cid), days)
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

    def _run_digest(self, batch, channel_ids):
        _, channels = load_rules()
        errors = []
        for cid in channel_ids:
            if self._stop.is_set():
                # دفعة ناقصة لا تُختم مجلوبة؛ المجدول يعيدها كاملة
                self.progress["state"] = "stopped"
                return
            ch = channels.get(int(cid))
            self.progress["current"] = ch.name if ch else str(cid)
            try:
                _, models = self._fetch_digest(
                    int(cid), batch["window_start"], batch["window_end"])
                _store_digest_channel(batch["id"], cid, models)
            except Exception as e:  # قناة فاشلة لا توقف الدفعة
                errors.append({"channel": self.progress["current"],
                               "error": str(e)})
                self.progress["errors"].append(errors[-1])
            self.progress["done"] += 1
            self.progress["last_update"] = digest_last_updated_at()
        _finish_digest_batch(batch["id"], errors)
        self.progress["state"] = "done"
        self.progress["current"] = ""


JOB = RefreshJob()


# ---------- digest: دفعات 10 صباحًا و4 عصرًا بنطاقها فقط ----------

def _boundary(day, hour):
    return datetime.combine(day, day_time(hour), tzinfo=CAIRO)


def digest_boundaries(now=None):
    """(بداية نطاق الدفعة الحالية، ميعادها، الميعاد اللي بعده)
    بتوقيت القاهرة: دفعة 10 نطاقها من 4 عصر امبارح، ودفعة 4 نطاقها
    من 10 صباحًا."""
    now = (now or datetime.now(CAIRO)).astimezone(CAIRO)
    today = [_boundary(now.date(), h) for h in DIGEST_HOURS]
    past = [b for b in today if b <= now]
    if past:
        current = past[-1]
    else:
        current = _boundary(now.date() - timedelta(days=1),
                            DIGEST_HOURS[-1])
    if current.hour == DIGEST_HOURS[0]:
        start = _boundary(current.date() - timedelta(days=1),
                          DIGEST_HOURS[-1])
        nxt = _boundary(current.date(), DIGEST_HOURS[-1])
    else:
        start = _boundary(current.date(), DIGEST_HOURS[0])
        nxt = _boundary(current.date() + timedelta(days=1),
                        DIGEST_HOURS[0])
    return start, current, nxt


def _next_boundary(boundary):
    if boundary.hour == DIGEST_HOURS[0]:
        return _boundary(boundary.date(), DIGEST_HOURS[-1])
    return _boundary(boundary.date() + timedelta(days=1), DIGEST_HOURS[0])


def _parse_iso(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=CAIRO)


def digest_state():
    state = DIGEST.read() or {}
    return {"batches": state.get("batches", []),
            "last_boundary": state.get("last_boundary")}


def _new_batch(boundary):
    start, _, _ = digest_boundaries(boundary)
    return {"id": boundary.isoformat(),
            "window_start": start.isoformat(),
            "window_end": boundary.isoformat(),
            "fetched_at": None, "channels": {}, "errors": []}


def ensure_digest(now=None, job=None):
    """يجهز الدفعات المستحقة بمواعيدها ويبدأ جلب أول ناقصة.

    أول تشغيل: دفعة الميعاد الحالي فقط، لا تاريخ قديم. بعدها كل
    ميعاد يعدي ولو البرنامج مقفول تتجهز دفعته بنطاقها وتقف في
    الطابور ورا اللي قبلها، فلا تضيع ولا تحل محل دفعة لم تخلص.
    المعاينة لا علاقة لها بهذا كله."""
    job = job or JOB
    _, current, _ = digest_boundaries(now)
    state = digest_state()
    last = _parse_iso(state["last_boundary"])
    if last is None:
        due = [current]
    else:
        due, boundary = [], _next_boundary(last.astimezone(CAIRO))
        while boundary <= current:
            due.append(boundary)
            boundary = _next_boundary(boundary)
    if due:
        known = {b["id"] for b in state["batches"]}
        batches = state["batches"] + [_new_batch(b) for b in due
                                      if b.isoformat() not in known]
        DIGEST.write({"batches": batches,
                      "last_boundary": current.isoformat()})
        state = digest_state()
    for batch in state["batches"]:
        if not batch.get("fetched_at"):
            return job.start_digest(batch)
    return False


def _store_digest_channel(batch_id, channel_id, models):
    def fn(state):
        for batch in state.get("batches", []):
            if batch["id"] == batch_id:
                batch.setdefault("channels", {})[str(channel_id)] = {
                    "updated_at": int(time.time()), "models": models}
        return state
    DIGEST.update(fn)


def _finish_digest_batch(batch_id, errors):
    def fn(state):
        for batch in state.get("batches", []):
            if batch["id"] == batch_id:
                batch["fetched_at"] = int(time.time())
                batch["errors"] = errors
        return state
    DIGEST.update(fn)


def current_digest_batch():
    batches = digest_state()["batches"]
    return batches[0] if batches else None


def digest_queue_count():
    return max(0, len(digest_state()["batches"]) - 1)


def digest_last_updated_at():
    times = [e.get("updated_at") or 0
             for b in digest_state()["batches"]
             for e in (b.get("channels") or {}).values()]
    return max(times) if times else None


def start_digest_scheduler(job=None, interval=60):
    """مجدول digest: يفحص المواعيد كل دقيقة طول ما البرنامج شغال،
    فيبدأ جلب الدفعة في ميعادها من غير ما يستنى فتح الصفحة."""
    job = job or JOB

    def loop():
        while True:
            try:
                ensure_digest(job=job)
            except Exception:
                pass  # فشل فحص لا يوقع البرنامج؛ الدقيقة الجاية تعيد
            time.sleep(interval)

    thread = threading.Thread(target=loop, daemon=True)
    thread.start()
    return thread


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


def _ignored_set():
    return {(int(e["channel_id"]), e.get("normalized"))
            for e in ignored_texts()}


def _visible(models, folder, ignored):
    out = [m for m in models
           if (not folder or m.get("folder") == folder)
           and not _is_ignored(m, ignored)]
    out.sort(key=lambda m: m.get("date") or "", reverse=True)
    return out


def model_by_key(key):
    """موديل بمفتاحه من كاش المعاينة أو دفعات digest، حتى لو كان
    نصه متجاهلًا. الاختيار من أي صفحة يلاقي موديله."""
    for entry in CACHE.read().values():
        for model in entry.get("models", []):
            if model.get("key") == key:
                return model
    for batch in digest_state()["batches"]:
        for entry in (batch.get("channels") or {}).values():
            for model in entry.get("models", []):
                if model.get("key") == key:
                    return model
    return None


def preview_filter():
    """فلتر المعاينة المحفوظ: القسم والمدة والقنوات، يفضل زي ما سابه
    لو خرج لصفحة تانية ورجع، ويبقى بعد تحديث البرنامج في data/."""
    saved = STATE.read().get("preview_filter") or {}
    return saved if isinstance(saved, dict) else {}


def save_preview_filter(folder, date_from, date_to, channel_ids):
    value = {"folder": folder, "from": date_from, "to": date_to,
             "channels": [int(i) for i in channel_ids]}
    STATE.update(lambda s: {**s, "preview_filter": value})
    return value


def filter_models_by_date(models, date_from, date_to):
    """موديلات المدة المختارة بس، بتاريخ البوست بتوقيت القاهرة،
    والطرفان داخلين. موديل بلا تاريخ لا يدخل مدة محددة."""
    def day(value):
        try:
            return datetime.strptime(str(value), "%Y-%m-%d").date()
        except (TypeError, ValueError):
            return None
    start, end = day(date_from), day(date_to)
    if start is None or end is None:
        return models
    if start > end:
        start, end = end, start
    out = []
    for model in models:
        when = _parse_iso(model.get("date"))
        if when and start <= when.astimezone(CAIRO).date() <= end:
            out.append(model)
    return out


def cached_models(folder=None, channel_id=None):
    """موديلات المعاينة من كاشها وحدها. النصوص المتجاهلة لا تظهر."""
    models = [m for cid, entry in CACHE.read().items()
              if channel_id is None or int(cid) == int(channel_id)
              for m in entry.get("models", [])]
    return _visible(models, folder, _ignored_set())


def digest_models(folder=None):
    """موديلات دفعة digest الحالية وحدها، بنطاقها الزمني، من كاش
    الدفعات. كاش المعاينة لا يدخل هنا أبدًا."""
    batch = current_digest_batch()
    if not batch:
        return []
    models = [m for entry in (batch.get("channels") or {}).values()
              for m in entry.get("models", [])]
    return _visible(models, folder, _ignored_set())


def clear_digest():
    """خلصت: الدفعة الحالية تخلص وتتشال، واللي وراها في الطابور
    تظهر مكانها، ولو ما فيش تفضل الصفحة فاضية لحد الميعاد الجاي."""
    state = digest_state()
    if not state["batches"]:
        return 0
    done = state["batches"].pop(0)
    DIGEST.write(state)
    return sum(len(e.get("models", []))
               for e in (done.get("channels") or {}).values())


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
