"""الاختيار والتسعير والمراجعة: التحليل يبدأ من أول اختيار في الخلفية.

الأضعف للاسم والقسم بصورة 256، والأقوى للمجمعة وصورة واحدة لكل لون
دفعات 5 وينزل لأصغر عند الوقوع ويعيد اللي وقع وينزل للبديل. الدهب
من غير ألوان ولا مجمعة. أي قرار يدوي مقفول: تحليل وصل بعدين لا يغيره،
يتطبق بس على اللي لسه ما اتلمسش. المراجعة تفتح من غير انتظار الكل،
وكل موديل يجهز يتعلم جاهز. لا رفع هنا — الرفع قسم لاحق بعد الاعتماد.
"""
import threading
import time

from app.ai import providers
from app.config import DATA, ORIGINALS
from app.core.storage import JsonStore
from app.rules import shoe_name
from app.services import catalog

STORE = JsonStore(DATA / "selection.json", {"items": [], "custom_colours": []})
LIGHT_BATCH = 11   # كما اختُبر: طلب 11 موديل عند الأضعف ثوانٍ
STRONG_BATCH = 5   # دفعات 5 عند الأقوى، وتنزل عند الوقوع


def items():
    return STORE.read().get("items", [])


def custom_colours():
    return STORE.read().get("custom_colours", [])


def _save(fn):
    return STORE.update(fn)


def _find(state, key):
    return next((x for x in state["items"] if x["key"] == key), None)


def is_selected(key):
    return any(x["key"] == key for x in items())


def selected_keys():
    return {x["key"] for x in items()}


def toggle(model):
    """اختيار/إلغاء من الموديلات أو المعاينة. الاختيار يبدأ التحليل فورًا."""
    if is_selected(model["key"]):
        _save(lambda s: {**s, "items": [x for x in s["items"]
                                        if x["key"] != model["key"]]})
        return False
    item = {"key": model["key"], "folder": model.get("folder"),
            "code": model.get("code"), "caption": model.get("caption") or "",
            "link": model.get("link"), "sizes": model.get("sizes") or [],
            "size_display": model.get("size_display"),
            "merchant_prices": model.get("prices") or [],
            "photo_msg_ids": model.get("photo_msg_ids") or [],
            "channel_id": model.get("channel_id"),
            "name": "", "category": "", "name_locked": False,
            "name_source": "", "upload_state": "", "upload_error": "",
            "category_locked": False, "photos": [], "photos_ready": False,
            "light": "pending", "strong": "pending" if model.get("folder") != "دهب" else "done",
            "approved": False, "excluded_order": [], "error": "",
            "light_error": "", "strong_error": ""}
    # طبقة أولى لاسم الأحذية: قاعدة قناته من الوصف، والفشل للذكاء
    if item["folder"] == "احذية":
        rule_name = shoe_name.extract(item["channel_id"], item["caption"])
        if rule_name:
            item["name"], item["name_source"] = rule_name, "rule"
    _save(lambda s: {**s, "items": s["items"] + [item]})
    WORKER.wake()
    return True


def remove(key):
    """حذف موديل بالكامل من الاختيارات من صفحة المراجعة."""
    before = items()
    _save(lambda s: {**s, "items": [x for x in s["items"]
                                    if x["key"] != key]})
    return len(before) != len(items())


def mark_uploaded(key, link):
    _update_item(key, lambda x: x.update(uploaded_link=link,
                                         upload_state="uploaded",
                                         upload_error=""))


def mark_uploading(key):
    _update_item(key, lambda x: x.update(upload_state="uploading",
                                         upload_error=""))


def mark_upload_failed(key, error):
    _update_item(key, lambda x: x.update(upload_state="failed",
                                         upload_error=str(error)))


def review_items():
    """المراجعة: اللي اتضغط رفعه يختفي منها ويروح حالة الرفع."""
    return [x for x in items()
            if x.get("upload_state") not in ("uploading", "uploaded",
                                             "failed")]


def upload_items():
    return [x for x in items() if x.get("upload_state")]


def _update_item(key, fn):
    def apply(state):
        item = _find(state, key)
        if item is not None:
            fn(item)
        return state
    return _save(apply)


# ---------- قرارات يدوية مقفولة ----------

def set_photo(key, i, state=None, colour=None):
    def fn(item):
        for p in item["photos"]:
            if p["i"] == i:
                if state is not None:
                    p["state"] = state
                    p["locked"] = True
                    order = [x for x in item["excluded_order"] if x != i]
                    if state == "excluded":
                        order.append(i)
                    item["excluded_order"] = order
                if colour is not None:
                    p["colour"] = colour
                    p["colour_locked"] = True
                    if colour:
                        p["state"] = "selected"
                        p["locked"] = True
    _update_item(key, fn)
    if colour:
        _save(lambda s: {**s, "custom_colours": s["custom_colours"] +
                         ([colour] if colour not in s["custom_colours"] else [])})


def undo_exclude(key):
    def fn(item):
        if item["excluded_order"]:
            i = item["excluded_order"].pop()
            for p in item["photos"]:
                if p["i"] == i:
                    p["state"] = "selected"
                    p["locked"] = True
    _update_item(key, fn)


def edit_data(key, name=None, code=None, sizes=None, category=None):
    """تعديل يدوي يقفل الاسم/القسم فلا يغيرهما تحليل وصل بعدين."""
    def fn(item):
        if name is not None:
            item["name"], item["name_locked"] = name, True
        if code is not None:
            item["code"] = code
        if sizes is not None:
            item["sizes"] = sizes
        if category is not None:
            item["category"], item["category_locked"] = category, True
    _update_item(key, fn)


def problems(item):
    sel = [p for p in item["photos"] if p.get("state") == "selected"]
    out = []
    if not item["photos_ready"]:
        out.append("الصور لسه بتتجاب")
    if not sel:
        out.append("مفيش صورة مختارة")
    if len(sel) > 8:
        out.append(f"المختار {len(sel)} والموقع آخره 8")
    if item["folder"] != "دهب":
        seen, no_colour = set(), 0
        for p in sel:
            c = (p.get("colour") or "").strip()
            if not c:
                no_colour += 1
            elif c in seen:
                out.append(f"لون «{c}» مختار في صورتين")
            else:
                seen.add(c)
        if no_colour:
            out.append(f"{no_colour} صورة مختارة من غير لون")
    if not (item.get("name") or "").strip():
        out.append("الاسم ناقص")
    if not (item.get("category") or "").strip():
        out.append("القسم ناقص")
    return out


def approve(key):
    item = next((x for x in items() if x["key"] == key), None)
    if item is None:
        raise ValueError("موديل غير مختار")
    probs = problems(item)
    if probs:
        raise ValueError("؛ ".join(probs))
    _update_item(key, lambda x: x.update(approved=True))
    return True


def retry_failed(key=None):
    """إعادة تحليل اللي وقع بس، من غير لمس اختيارات أو قرارات يدوية
    أو أسعار. بعد إصلاح المفتاح/الاسم يقدر يعيد من المراجعة نفسها."""
    count = 0

    def fn(state):
        nonlocal count
        for item in state["items"]:
            if key is not None and item["key"] != key:
                continue
            changed = False
            if item.get("light") == "failed":
                item["light"], item["light_error"] = "pending", ""
                changed = True
            if item.get("strong") == "failed":
                item["strong"], item["strong_error"] = "pending", ""
                changed = True
            if changed:
                count += 1
        return state

    _save(fn)
    if count:
        WORKER.wake()
    return count


# ---------- تطبيق نتائج التحليل بلا لمس المقفول ----------

def apply_light(results):
    def fn(state):
        for key, r in results.items():
            item = _find(state, key)
            if item is None:
                continue
            if (r.get("name") and not item["name_locked"]
                    and item.get("name_source") != "rule"):
                item["name"] = r["name"]
                item["name_source"] = "ai"
            if r.get("category") and not item["category_locked"]:
                item["category"] = r["category"]
            item["light"] = "done"
            item["light_error"] = ""
        return state
    _save(fn)


def apply_strong(results):
    def fn(state):
        for key, r in results.items():
            item = _find(state, key)
            if item is None or item["folder"] == "دهب":
                continue
            combined, keep = set(r.get("combined") or []), set(r.get("keep") or [])
            for p in item["photos"]:
                if p.get("locked"):
                    continue  # قرار يدوي مقفول لا يغيره تحليل وصل بعدين
                if p["i"] in combined or (keep and p["i"] not in keep):
                    p["state"] = "excluded"
                    if p["i"] not in item["excluded_order"]:
                        item["excluded_order"].append(p["i"])
                elif p["i"] in keep:
                    p["state"] = "selected"
            item["strong"] = "done"
            item["strong_error"] = ""
        return state
    _save(fn)


# ---------- عامل الخلفية ----------

class Worker:
    """طابور محفوظ في الحالة نفسها: اللي خلص ما يتعادش، واللي وقع
    يتعاد بدفعة أصغر ثم ينزل للبديل، وآخر حاجة يدوي في المراجعة."""

    def __init__(self, fetch_originals=None, light_fn=None, strong_fn=None,
                 sleep=time.sleep, autostart=True):
        self._fetch = fetch_originals
        self._light = light_fn or providers.name_category
        self._strong = strong_fn or providers.combined_keep
        self._sleep = sleep
        self._autostart = autostart
        self._wake = threading.Event()
        self._thread = None
        self._lock = threading.Lock()

    def wake(self):
        if not self._autostart:
            return
        self._wake.set()
        with self._lock:
            if not self._thread or not self._thread.is_alive():
                self._thread = threading.Thread(target=self._loop, daemon=True)
                self._thread.start()

    def _loop(self):
        while True:
            self._wake.wait(timeout=30)
            self._wake.clear()
            try:
                self.run_once()
            except Exception:
                pass  # حالة كل موديل محفوظة؛ المراجعة لا تقف أبدًا

    def _fetch_photos(self, item):
        if self._fetch is not None:
            return self._fetch(item)
        from app.telegram.reader import fetch_originals
        return fetch_originals(item)

    def run_once(self):
        settings = catalog.settings()
        # 1) الصور الأصلية أولًا، مرتبطة بنسخ تحليلها
        for item in items():
            if not item["photos_ready"]:
                try:
                    photos = self._fetch_photos(item)
                    for p in photos:
                        p.update(state="selected", colour="",
                                 locked=False, colour_locked=False)
                    _update_item(item["key"], lambda x, ph=photos: x.update(
                        photos=ph, photos_ready=True, error=""))
                except Exception as e:
                    _update_item(item["key"],
                                 lambda x, e=e: x.update(error=str(e)))
        # طبقة أولى لاسم الأحذية لمن اختير قبل تفعيل القواعد
        for item in items():
            if (item["folder"] == "احذية" and not item.get("name")
                    and not item.get("name_locked")):
                rule_name = shoe_name.extract(item.get("channel_id"),
                                              item.get("caption"))
                if rule_name:
                    _update_item(item["key"], lambda x, n=rule_name:
                                 x.update(name=n, name_source="rule"))
        # 2) الأضعف: قسم من الصورة، واسم من الصورة لو القاعدة فشلت
        pending = [x for x in items() if x["light"] == "pending"
                   and x["photos_ready"]]
        for start in range(0, len(pending), LIGHT_BATCH):
            batch = pending[start:start + LIGHT_BATCH]
            # الصورة فقط للأضعف: الكابشن لا يدخل الحمولة أصلًا
            payload = [{"key": x["key"], "folder": x["folder"],
                        "image256": str(ORIGINALS / x["photos"][0]["img256"])
                        if x["photos"] else None} for x in batch]
            try:
                results = self._light(settings, payload)
                apply_light(results)
                for x in batch:  # رد ناقص: يتعلم بالسبب بدل ما يعلق
                    if x["key"] not in results:
                        _update_item(x["key"], lambda it: it.update(
                            light="failed",
                            light_error="رد الخدمة ناقص: ما وصلش اسم وقسم "
                                        "الموديل ده"))
            except providers.ProviderError as e:
                for x in batch:  # وقع: يدوي، والسبب الحقيقي محفوظ ومعروض
                    _update_item(x["key"], lambda it, e=e: it.update(
                        light="failed", light_error=str(e)))
        # 3) الأقوى: مجمعة وصورة لكل لون، دفعات 5 تنزل عند الوقوع
        pending = [x for x in items() if x["strong"] == "pending"
                   and x["photos_ready"] and x["folder"] != "دهب"]
        self._run_strong(settings, pending, STRONG_BATCH, backup=False)

    def _run_strong(self, settings, pending, size, backup, prior_error=""):
        if not pending:
            return
        for start in range(0, len(pending), size):
            batch = pending[start:start + size]
            payload = [{"key": x["key"],
                        "images800": [str(ORIGINALS / p["img800"])
                                      for p in x["photos"]]} for x in batch]
            try:
                results = self._strong(settings, payload, backup=backup)
                apply_strong(results)
                for x in batch:  # رد ناقص: بالسبب بدل ما يعلق pending
                    if x["key"] not in results:
                        _update_item(x["key"], lambda it: it.update(
                            strong="failed",
                            strong_error="رد الخدمة ناقص: ما وصلش تحليل "
                                         "صور الموديل ده"))
            except providers.ProviderError as e:
                if size > 1:  # ينزل لأصغر ويعيد اللي وقع
                    self._sleep(2)
                    self._run_strong(settings, batch, max(1, size // 2),
                                     backup, prior_error=str(e))
                elif not backup:  # ينزل للخدمة البديلة
                    self._run_strong(settings, batch, 1, backup=True,
                                     prior_error=str(e))
                else:  # الكل وقع: يدوي، وبسببي القوي والبديلة معًا
                    detail = str(e)
                    if prior_error and prior_error != detail:
                        detail = f"القوي: {prior_error}؛ البديلة: {detail}"
                    for x in batch:
                        _update_item(x["key"], lambda it, d=detail: it.update(
                            strong="failed", strong_error=d))


WORKER = Worker()
