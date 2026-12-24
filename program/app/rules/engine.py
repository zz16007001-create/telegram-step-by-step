"""محرك قواعد القنوات — يطبّق ملف telegram-channel-rules.json وحده.

لا استخراج خارج القواعد: كل نمط يأتي من ملف القواعد الخاص بالقناة.
الترتيب كما في القواعد: حذف الذيول (strip) ثم الاستبعاد أولًا،
ثم الكود، ثم الأسعار بمعناها (الأخص قبل الأعم / priority تصاعديًا،
وأي موضع ادّعاه نمط أخصّ لا يُعاد بنمط أعمّ)، ثم المقاسات للأحذية فقط.
الغامض يروح مراجعة بسبب مكتوب، ولا يُخمَّن شيء.
كلمات التكرار وإعادة النشر (تكرار/اسرع تكرار) تُتجاهل نهائيًا بقرار صاحب
البرنامج: كل ظهور يُعرض بترتيب النشر الطبيعي، بلا رسالة وبلا تجميع أو حذف مكرر.

صيغ الملف الثلاث (أحذية/شنط/دهب) تُطبَّع هنا إلى شكل واحد دون تغيير الأنماط.
"""
import json
import re
import unicodedata
from pathlib import Path

from app.config import DATA, FOLDERS, RULES_PATH

USER_RULES_PATH = DATA / "user-rules.json"
DISCOVERED_PATH = DATA / "discovered_channels.json"

_ARABIC_INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def _digits(text):
    return str(text).translate(_ARABIC_INDIC)


def normalize_gold(text):
    """خطوات normalization المكتوبة في قواعد الدهب (نفسها لكل قنواته)."""
    t = _digits(text or "")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")  # التشكيل
    t = t.replace("ـ", "")                                        # التطويل
    t = re.sub(r"[إأآٱ]", "ا", t)                                  # الهمزات
    t = t.replace("ى", "ي").replace("ة", "ه")
    return t.lower()


def _patterns(section):
    if isinstance(section, list):
        return section
    if isinstance(section, dict):
        return section.get("patterns") or []
    return []


def _compile(pat):
    src = pat.get("pattern") or pat.get("regex")
    if not src:
        return None
    flags = 0
    for f in pat.get("flags") or []:
        flags |= getattr(re, str(f).upper(), 0)
    try:
        return re.compile(src, flags)
    except re.error:
        return None


class Channel:
    def __init__(self, cid, raw):
        self.id = int(cid)
        self.raw = raw
        self.name = raw.get("name") or str(cid)
        self.folder = raw.get("folder")
        self.username = raw.get("username")
        self.generic = bool(raw.get("generic"))
        self.has_user_rules = False
        self.code_patterns = [] if self.folder == "دهب" else _patterns(raw.get("code_rules"))
        self.price_patterns = _patterns(raw.get("price_rules"))
        self.size_patterns = _patterns(raw.get("size_rules")) if self.folder == "احذية" else []
        self.exclude_patterns = _patterns(raw.get("exclude_rules"))
        self.review_patterns = raw.get("review_patterns") or []
        cr = raw.get("code_rules") if isinstance(raw.get("code_rules"), dict) else {}
        self.code_expected = cr.get("expected")  # شنط: present/absent_expected/...
        self.code_absence = cr.get("absence")
        if isinstance(self.code_absence, dict):
            self.code_absence = self.code_absence.get("interpretation")
        for group in (self.code_patterns, self.price_patterns, self.size_patterns,
                      self.exclude_patterns, self.review_patterns):
            for p in group:
                p["_rx"] = _compile(p)

    @property
    def code_expected_here(self):
        """هل غياب الكود في هذه القناة يستحق مراجعة؟ بحسب القواعد وحدها."""
        if not self.code_patterns:
            return False  # لا نمط كود أصلًا (دهب/قناة بلا كود) — لا يُخترع
        if self.code_expected == "absent_expected":
            return False
        return True

    def post_link(self, msg_id):
        if self.username:
            return f"https://t.me/{self.username}/{msg_id}"
        return f"https://t.me/c/{self.id}/{msg_id}"


def generic_channel(cid, name, folder, username=None):
    """قناة جديدة في فولدر المتابعة بلا قواعد خاصة بعد.

    قواعد عامة حذرة فقط: سعر/كود/مقاسات مكتوبة بعلامة صريحة،
    وكل موديل يروح مراجعة ولا يُقبل تلقائيًا أبدًا لحد ما صاحب
    البرنامج يضيف قواعدها الخاصة من زر «أضف قاعدة».
    """
    raw = {"name": name or str(cid), "folder": folder,
           "username": username, "generic": True,
           "code_rules": {"patterns": [] if folder == "دهب" else [
               {"id": "generic_code",
                "pattern": r"(?i)(?:code|cod|كود|رقم الموديل)\s*[:#\-]?\s*(?P<code>[A-Za-z]*[0-9][A-Za-z0-9\-/]*)"}]},
           "price_rules": {"patterns": [
               {"id": "generic_price_shop",
                "pattern": r"(?i)(?:price\s*shop|سعر المحل|سعر الجملة)\s*[:\-]?\s*(?P<price>[0-9]+(?:[.,][0-9]+)?)",
                "meaning_ar": "سعر محل مكتوب صراحة — قناة بلا قواعد خاصة"},
               {"id": "generic_price_online",
                "pattern": r"(?i)(?:price\s*online|سعر النت|سعر الأونلاين|سعر الاونلاين)\s*[:\-]?\s*(?P<price>[0-9]+(?:[.,][0-9]+)?)",
                "meaning_ar": "سعر نت مكتوب صراحة — قناة بلا قواعد خاصة"},
               {"id": "generic_price",
                "pattern": r"(?i)(?:price|السعر|سعر)\s*[:\-]?\s*(?P<price>[0-9]+(?:[.,][0-9]+)?)[ \t]*(?:جنيه|ج)?",
                "meaning_ar": "سعر مكتوب صراحة ومعناه غير مؤكد — قناة بلا قواعد خاصة"}]},
           "size_rules": {"patterns": [
               {"id": "generic_sizes",
                "pattern": r"(?i)(?:size|مقاسات|مقاس)\s*[:\-]?\s*(?P<lo>[0-9]{2})\s*[/\-]\s*(?P<hi>[0-9]{2})"}]}
           if folder == "احذية" else {"patterns": []},
           "exclude_rules": {"patterns": []}}
    return Channel(cid, raw)


_rules_cache = {}


def _stamp(path):
    try:
        st = Path(path).stat()
        return (st.st_mtime_ns, st.st_size)
    except OSError:
        return None


def load_rules(path=RULES_PATH, user_rules=None):
    """قواعد القنوات النهائية + قواعد صاحب البرنامج المضافة آخر طبقة دائمًا.

    user_rules: قائمة قواعد مضافة (من data/user-rules.json افتراضيًا عند
    القراءة من المسار الافتراضي) — لا تسبق القديم أبدًا فلا تكسره.
    """
    default_path = Path(path) == RULES_PATH
    cache_key = None
    if user_rules is None and default_path:
        # قراءة ملف القواعد 1.3 ميجا وتفسيره مرة واحدة ما دام لم يتغير،
        # بدل تكراره مع كل صفحة وقناة — من أسباب ثقل التنقل والتحديث.
        cache_key = (_stamp(path), _stamp(USER_RULES_PATH),
                     _stamp(DISCOVERED_PATH))
        if cache_key in _rules_cache:
            return _rules_cache[cache_key]
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if user_rules is None and default_path:
        try:
            user_rules = json.loads(USER_RULES_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            user_rules = []
    by_channel = {}
    for rule in user_rules or []:
        by_channel.setdefault(int(rule["channel_id"]), []).append(rule)
    channels = {}
    for cid, raw in (data.get("channels") or {}).items():
        ch = Channel(cid, raw)
        if ch.folder not in FOLDERS:
            continue
        for rule in by_channel.get(ch.id, []):
            pat = {"id": rule["id"], "pattern": rule["pattern"],
                   "flags": ["IGNORECASE"], "user_rule": True,
                   "priority": 999, "role": rule.get("role")}
            pat["_rx"] = _compile(pat)
            target = {"code": ch.code_patterns, "price": ch.price_patterns,
                      "sizes": ch.size_patterns}[rule["field"]]
            if ch.folder == "دهب" and rule["field"] != "price":
                continue
            target.append(pat)
        channels[ch.id] = ch
    if default_path and cache_key is not None:
        # قنوات اكتُشفت في فولدرات المتابعة وليست في ملف القواعد:
        # تظهر بتحذير وتتعامل بقواعد عامة حذرة ومراجعة دائمًا.
        try:
            discovered = json.loads(
                DISCOVERED_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            discovered = []
        for entry in discovered or []:
            try:
                cid = int(entry["id"])
            except (KeyError, TypeError, ValueError):
                continue
            if cid in channels or entry.get("folder") not in FOLDERS:
                continue
            ch = generic_channel(cid, entry.get("name"),
                                 entry["folder"], entry.get("username"))
            for rule in by_channel.get(cid, []):
                pat = {"id": rule["id"], "pattern": rule["pattern"],
                       "flags": ["IGNORECASE"], "user_rule": True,
                       "priority": 999, "role": rule.get("role")}
                pat["_rx"] = _compile(pat)
                if ch.folder == "دهب" and rule["field"] != "price":
                    continue
                {"code": ch.code_patterns, "price": ch.price_patterns,
                 "sizes": ch.size_patterns}[rule["field"]].append(pat)
                ch.has_user_rules = True
            channels[cid] = ch
    for cid, rules in by_channel.items():
        if cid in channels and rules:
            channels[cid].has_user_rules = True
    result = (data.get("meta") or {}, channels)
    if cache_key is not None:
        _rules_cache.clear()
        _rules_cache[cache_key] = result
    return result


def _meaning(pat):
    return (pat.get("meaning_ar") or pat.get("semantic") or pat.get("meaning")
            or pat.get("description_ar") or pat.get("rule") or pat.get("id") or "")


def _price_value(pat, m):
    if pat.get("fixed_value") is not None:
        return pat["fixed_value"], str(pat["fixed_value"])
    gd = m.groupdict()
    raw = None
    if gd.get("price") is not None:
        raw = gd["price"]
    elif gd.get("value") is not None:
        raw = gd["value"]
    elif pat.get("value_group"):
        try:
            raw = m.group(pat["value_group"])
        except (IndexError, error_types()):
            raw = None
    if raw is None:
        # نمط بلا مجموعة قيمة مسماة: آخر مجموعة رقمية في التطابق
        for g in reversed(m.groups()):
            if g and re.fullmatch(r"[0-9٠-٩]+(?:[.,][0-9٠-٩]+)?", g.strip()):
                raw = g
                break
    if raw is None:
        return None, None
    if pat.get("value_formula_ar") and len(m.groups()) >= 2:
        # صيغة مكتوبة في القواعد: مجموعة2 + مجموعة1 ÷ 10 (5. 52 = 52.5)
        try:
            return float(_digits(m.group(2))) + float(_digits(m.group(1))) / 10, raw
        except (TypeError, ValueError):
            pass
    txt = _digits(str(raw)).replace(",", "").strip()
    try:
        val = float(txt)
    except ValueError:
        return None, raw
    return (int(val) if val == int(val) else val), raw



def _display_line(work, m):
    """سطر التاجر كما كُتب حول التطابق، مقصوصًا عند حدود التطابق."""
    start = work.rfind("\n", 0, m.start()) + 1
    end = work.find("\n", m.end())
    if end == -1:
        end = len(work)
    line = work[start:end].strip()
    matched = m.group(0).strip()
    # إن كان السطر أطول بكثير من التطابق (كلام زائد) اعرض التطابق نفسه
    return matched if len(line) > len(matched) + 24 else line


def apply_rules(ch, caption):
    """يطبّق قواعد القناة على نص واحد. يرجع dict جاهز للعرض."""
    text = caption or ""
    work = normalize_gold(text) if ch.folder == "دهب" else text
    result = {
        "status": "accepted",          # accepted | review | excluded
        "reasons": [],                 # أسباب المراجعة/الاستبعاد كما في القواعد
        "code": None,
        "prices": [],                  # {value, raw, meaning, pattern_id, role}
        "sizes": None,                 # [37..41] للأحذية فقط
        "size_note": None,
        "matched": [],                 # معرّفات الأنماط التي طابقت (شفافية)
        "display": [],                 # سطور العرض بصيغة التاجر كما كُتبت، بلا شرح
    }
    review = result["reasons"]

    # ١) حذف الذيول قبل الاستخراج (دهب: هواتف/روابط حجز)
    for pat in ch.exclude_patterns:
        if pat.get("action") == "strip_before_extraction" and pat["_rx"]:
            work, n = pat["_rx"].subn(" ", work)
            if n:
                result["matched"].append(pat["id"])

    # ٢) الاستبعاد أولًا
    conditional_excludes = []
    for pat in ch.exclude_patterns:
        action = pat.get("action")
        if action == "strip_before_extraction" or not pat["_rx"]:
            continue  # بلا regex = ملاحظة وصفية في القواعد، لا تُطبَّق آليًا
        if not pat["_rx"].search(work):
            continue
        result["matched"].append(pat["id"])
        meaning = _meaning(pat)
        if action == "review_only" or str(pat["id"]).startswith("tag_"):
            review.append(meaning)
        elif "إن غاب السعر والكود" in meaning or "فقط إن غاب" in meaning:
            conditional_excludes.append(meaning)
        elif "يراجع" in meaning or "يراجَع" in meaning or "تراجع" in meaning:
            review.append(meaning)
        else:
            result["status"] = "excluded"
            result["reasons"] = [meaning]
            return result

    # ٣) الكود — طبقات: النمط الأساسي السائد أولًا، وأول نمط ينجح يقف
    codes, code_display = [], None
    for pat in ch.code_patterns:
        if not pat["_rx"]:
            continue
        found = []
        for m in pat["_rx"].finditer(work):
            val = (m.groupdict().get("code") or "").strip(" \t\r\n")
            if not val:
                continue
            if ch.folder == "شنط" and not re.search(r"[0-9٠-٩]", val):
                continue  # validation مكتوب في قواعد الشنط: يقبل فقط إن احتوى رقمًا
            if val not in found:
                found.append(val)
                if code_display is None:
                    code_display = _display_line(work, m)
        if found:
            result["matched"].append(pat["id"])
            codes = found
            break
    if len(codes) == 1:
        result["code"] = codes[0]
        if "/" in codes[0] and len([c for c in codes[0].split("/") if c]) > 1:
            review.append("أكواد متعددة في سطر واحد — لا يُربط بموديل واحد صامتًا")
    elif len(codes) > 1:
        result["code"] = " / ".join(codes)
        review.append(f"أكثر من كود في النص ({result['code']}) — مراجعة")

    # ٤) الأسعار بمعناها — الأخص أولًا، والموضع المُدّعى لا يُعاد
    pats = list(ch.price_patterns)
    if ch.folder == "شنط":
        pats.sort(key=lambda p: p.get("priority", 99))
    claimed = []  # (start, end) في نص العمل
    for pat in pats:
        if not pat["_rx"]:
            continue
        for m in pat["_rx"].finditer(work):
            s, e = m.span()
            if any(s < ce and cs < e for cs, ce in claimed):
                continue
            value, raw = _price_value(pat, m)
            if value is None:
                continue
            claimed.append((s, e))
            result["matched"].append(pat["id"])
            meaning = _meaning(pat)
            mg = pat.get("meaning_group")
            if mg:
                try:
                    named = m.group(mg)
                except IndexError:
                    named = None
                if named:
                    meaning = f"{meaning} ({named})"
            result["prices"].append({
                "value": value, "raw": raw, "meaning": meaning,
                "pattern_id": pat["id"], "role": pat.get("role"),
                "pattern_status": pat.get("status"),
                "display": _display_line(work, m), "pos": s,
            })
            if pat.get("status") in ("review", "review_only", "rare_template_review"):
                review.append(f"سعر بنمط مراجعة في القواعد: {meaning}")
            if pat.get("role") == "current_candidate":
                review.append(f"سعر مرشح بلا تأكيد في القواعد: {meaning}")
    # سعر سابق/أصلي وحده بلا سعر حالي = غامض
    roles = {p["role"] for p in result["prices"]}
    if result["prices"] and roles and roles <= {"previous", "original",
                                                  "previous_duplicate_of_original"}:
        review.append("سعر أصلي/سابق فقط بلا سعر حالي مكتوب — مراجعة")

    # استبعاد مشروط (شنط): رابط/هاتف ولا سعر ولا كود = لا منتج
    if conditional_excludes and not result["prices"] and not result["code"]:
        result["status"] = "excluded"
        result["reasons"] = conditional_excludes
        return result

    # ٥) المقاسات — أحذية فقط
    if ch.folder == "احذية":
        sizes, notes = _extract_sizes(ch, work, result)
        result["sizes"] = sizes
        result["size_note"] = notes
        if sizes is None and result["prices"]:
            review.append("لا مقاسات مستخرجة من النص بقواعد القناة — مراجعة")
    if ch.folder == "احذية" and result["sizes"] and not result["prices"]:
        review.append("مقاسات بلا سعر مستخرج بقواعد القناة — مراجعة")

    # ٦) أنماط مراجعة صريحة في القواعد (أحذية)
    # حارس نهائي: أي نمط مراجعة مبني على كلمات التكرار وحده لا يُطبَّق أبدًا،
    # حتى لو رجع لملف القواعد سهوًا.
    for pat in ch.review_patterns:
        if pat.get("id") == "review_repeat_marker":
            continue
        if pat["_rx"] and pat["_rx"].search(work):
            result["matched"].append(pat["id"])
            review.append(_meaning(pat))

    # ٧) غياب الكود/السعر بحسب قواعد القناة
    if result["prices"] and not result["code"] and ch.code_expected_here:
        review.append(ch.code_absence or "سعر بلا كود — مراجعة، لا يُخترع كود")
    if result["code"] and not result["prices"]:
        review.append("كود بلا سعر مستخرج بقواعد القناة — مراجعة")
    if not result["prices"] and not result["code"] and text.strip():
        review.append("لا سعر ولا كود طابق قواعد القناة — مراجعة، لا تخمين")
    if not text.strip():
        review.append("بلا نص تاجر — مراجعة")

    if getattr(ch, "generic", False) and not ch.has_user_rules:
        review.append("قناة جديدة بلا قواعد خاصة — قواعد عامة حذرة ومراجعة لحد ما تضيف قواعدها")

    # سطور العرض: الكود ثم الأسعار بترتيبها في الكابشن ثم المقاسات،
    # كل سطر بصيغة التاجر كما كُتبت وبلا أي شرح بجانبه.
    if result["code"] and ch.folder != "دهب":
        result["display"].append(code_display or result["code"])
    for price in sorted(result["prices"], key=lambda p: p.get("pos", 0)):
        result["display"].append(price.get("display") or str(price["value"]))
    if ch.folder == "احذية" and result["sizes"]:
        result["display"].append(result.get("size_display")
                                 or " ".join(str(x) for x in result["sizes"]))

    # إزالة تكرار الأسباب مع حفظ الترتيب
    seen, uniq = set(), []
    for r in review:
        if r and r not in seen:
            seen.add(r)
            uniq.append(r)
    result["reasons"] = uniq
    if uniq:
        result["status"] = "review"
    return result


def _extract_sizes(ch, work, result):
    """يرجع (قائمة مقاسات موسّعة أو None, ملاحظة). المدى المعكوس مراجعة."""
    for pat in ch.size_patterns:
        if not pat["_rx"]:
            continue
        m = pat["_rx"].search(work)
        if not m:
            continue
        result["matched"].append(pat["id"])
        gd = m.groupdict()
        if pat.get("status") == "review":
            result["reasons"].append(_meaning(pat) if pat.get("meaning")
                                      else f"نمط مقاسات مراجعة في القواعد: {pat['id']}")
            if gd.get("sizes"):
                nums = [int(_digits(x)) for x in re.findall(r"[0-9٠-٩]{2}", gd["sizes"])]
                return sorted(set(nums)) or None, "مقاسات متبقية كما كُتبت"
            continue
        if gd.get("sizes"):
            nums = [int(_digits(x)) for x in re.findall(r"[0-9٠-٩]{2}", gd["sizes"])]
            result["size_display"] = _display_line(work, m)
            return sorted(set(nums)) or None, None
        pairs = []
        if gd.get("lo") and gd.get("hi"):
            pairs.append((int(_digits(gd["lo"])), int(_digits(gd["hi"]))))
        if gd.get("lo1") and gd.get("hi1"):
            pairs.append((int(_digits(gd["lo1"])), int(_digits(gd["hi1"]))))
        if gd.get("lo2") and gd.get("hi2"):
            pairs.append((int(_digits(gd["lo2"])), int(_digits(gd["hi2"]))))
        if not pairs:
            # نمط بلا أرقام (مقاسات على الصور)
            result["reasons"].append("المقاسات على الصور لا في النص — مراجعة")
            return None, "على الصور"
        sizes = set()
        for lo, hi in pairs:
            if lo > hi:
                result["reasons"].append(f"مدى مقاسات معكوس كما كُتب ({lo}/{hi}) — مراجعة ولا يُعكس صامتًا")
                lo, hi = hi, lo
            if hi - lo > 15:
                result["reasons"].append(f"مدى مقاسات واسع شاذ ({lo}-{hi}) — مراجعة")
                continue
            sizes.update(range(lo, hi + 1))
        result["size_display"] = _display_line(work, m)
        return sorted(sizes) or None, None
    return None, None
