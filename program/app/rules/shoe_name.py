"""قواعد اسم موديل الأحذية من وصف التاجر — طبقة أولى قبل الذكاء.

مبنية على تحليل آخر 50 ثم آخر 100 وصف في كل قناة أحذية (23 ديسمبر 2026،
ملف قواعد-اسم-الموديل-قنوات-الاحذية). كل قاعدة مربوطة بمعرف
قناتها وممنوع تعميمها؛ الفشل يرجع None فيروح الاسم للذكاء من
الصورة، والقاعدة لا تخترع اسمًا أبدًا. الاسم الصالح = نوع + مميّز
حقيقي (خامة/تفصيلة/براند/رسمة/ستايل محدد)؛ النوع وحده أو مع مدح
فقط عام لا يصلح. الكود والسعر والمقاسات لا يدخلون الاسم أبدًا.
القسم يفضل الذكاء الأول في كل الحالات — هنا الاسم فقط.
"""
import re

# أنواع الحذاء كما تكتبها القنوات (بصيغها المختلفة)
TYPES = ("هاف بوت", "ميني بوط", "ميني بوت", "بوط طويل", "فوت وير",
         "هاف", "هاڤ", "بوط", "بوت", "كوتشي", "كوتش", "صابوه", "سابوه", "سابو",
         "صابو", "شوز", "بلارينا", "هيلز", "هليز", "كونفرس", "اسنكيرز",
         "اسنيكرز", "سنيكرز", "سنيكر", "اسكتشر", "سكتشر", "سكتشرز",
         "سكيتشر", "سيفتي", "فانس", "سليبر", "كروكس", "اجز", "أجز",
         "لكلوك", "كلوجز", "ديكولتيه", "half boat")
# مميّزات حقيقية: خامة/تفصيلة/ستايل محدد/رسمة
DISTINCTIVE = (
    "جلد", "شمواه", "شموه", "ستان", "تريكو", "فرو", "جينز", "ليكرا",
    "استرتش", "شراب", "استيك", "استك", "رباط", "فيونكة", "فيونكه",
    "إبزيم", "ابزيم", "سوسته", "سير", "شراشيب", "مبطن", "مبطنة",
    "اجز", "أجز", "جوبير", "فليه", "هاندميد", "هاند ميد", "طبي",
    "كاجوال", "كاچوال", "فورمال", "كلاسيك", "كلاسك", "فلات", "بيزك",
    "بزيك", "كركوديل", "بليسيه", "كابتونيه", "كاوبوي", "ميكس",
    "ووتربروف", "وتر بروف", "water proof", "حقن", "لازار", "كعب عريض",
    "نعل طبي", "ميموري فوم", "دبدوب", "يونيكورن", "ستيتش", "سبايدر",
    "كورتي", "شلبي", "نحله", "نحلة", "تايجر", "مربعات", "منقوش",
    "منفوخ", "كروازيه", "ورد", "بومه", "راننج", "رانينج", "سامبا",
    "اطفالي", "بناتي", "رجالي", "شتوي", "ميني", "طويل", "اكسسوار",
    "الماظ", "دهبي", "مطبطن", "خروج", "ناعم", "دافي", "٢ سير", "2 استك", "بيتلبس",
    "بيتي", "ايفا", "ايڤا", "رابر", "ستراس", "استرس", "اسكوتش", "سكوتش",
    "شرشيب", "ڤيرنيه", "فيرنيه", "لولي", "مضلع", "عباد الشمس", "فراشه",
    "فراشة", "راس السنه", "dog", "كعب", "رفيع", "عريض", "جدل",
    "كيتي", "تيكني", "كالار", "چينز", "بناتى")
# براندات كما تظهر في القنوات
BRANDS = ("nike", "adidas", "zara", "ugg", "ysl", "yls", "lv", "puma",
          "alo", "lacoste", "miu miu", "miumiu", "birken", "shein",
          "christian dior", "texas", "reebok", "gucci", "samba",
          "new balance", "air force", "campus", "super star", "اديداس",
          "نايك", "converse", "guess", "chanel", "loewe", "adides",
          "سان لوران", "فلانتينو")
# كلمات مدح/تسويق تُحذف ولا تصنع اسمًا
PRAISE = (
    "خطيررررر", "خطيرررر", "خطيررر", "خطيرر", "خطير", "ترندي",
    "تريندي", "ترينددي", "تحفه", "تحفة", "شيك", "جدااا", "جداا",
    "جدا", "جداً", "مستورد", "بالكامل", "بكامل", "مووت", "موووت",
    "فاشون", "fashion", "حريمي", "مريح", "مريحة", "عملي", "عملية",
    "كيوت", "يجنن", "رهيب", "خفيف", "طري", "طرى", "قيم", "عصري",
    "مميز", "مميزة", "جديد", "جديدة", "الاكثر", "الأكثر", "مبيعا",
    "طلبا", "طلبآ", "مبيعآ", "اساسي", "أساسي", "الوان", "ألوان",
    "مختلفه", "مختلفة", "بشكل", "موضوع", "استايل", "ستايل", "تصميم",
    "تركي", "شغل", "برندات", "براندات", "توب", "كواليتي", "كوالتي",
    "quality", "top", "trend", "تريند", "التريند", "موضه", "موضة",
    "ينافس", "البرندات", "في اللبس", "ف اللبس", "فى اللبس", "اللبس",
    "لعشاق", "التميز", "محبي", "حكاية", "يخطفك", "هيكسر", "الدنيا",
    "سهل", "التنسيق", "قالب", "مظبوط", "تكرار", "تكرارر", "تكراررر",
    "تكرارررر", "تكراررررر", "new", "collection", "winter", "wintre",
    "colletion", "lady", "ماركات", "ومميز", "ريشهه", "ريشة", "مكسر", "الي", "معانا",
    "كل سيزون", "احدث اشكال الموضه", "الأصلي", "الاصلي", "وصلت",
    "بسعرررر", "بسعر", "متريال", "ماتريال", "غير المنتشر", "جدًا",
    "بسيطه", "لوك", "الأنظار", "خامة", "خامات", "ممتازة", "ممتازه")
# عناوين تُتخطى قبل سطر الاسم
TITLES = ("new collection", "winter collection", "new wintre",
          "for dreamers", "trend", "تريند", "التريند", "محبي التميز",
          "اساسي معانا", "الاكثر مبيعا", "الأكثر مبيعا", "lady",
          "too", "boom", "farida", "trendy", "fashion", "sketchers",
          "converse", "الشتاء وحلوياته", "الشياكه كلها", "winter",
          "zara/winter", "الاكثر طلب", "الأكثر طلب", "تريند السيزون",
          "for baby", "new arrival", "for kids", "new", "winter2027",
          "collection winter")
# أسطر بيانات/إعلان توقف البحث أو تُستبعد
DATA_LINE = re.compile(
    r"^\s*(price|size|art|code|السعر|مقاس|مقاسات|الكود|كود|قالب|"
    r"دوران|الألوان|الالوان)\b", re.I)
EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF☀-➿️♥🤎🩶🤍🫶🔝✨⚡👌🔥❄️]+")
# توحيد إملاء ثابت واحد
NORMALIZE = (("هاڤ", "هاف"), ("بزيك", "بيزك"), ("صابوو", "صابو"),
             ("صابووه", "صابو"), ("كاچوال", "كاجوال"), ("شموه", "شمواه"),
             ("half boat", "هاف بوت"), ("water proof", "وتر بروف"))


def _clean_line(line):
    line = EMOJI.sub(" ", line or "")
    line = re.sub(r"[#*_~|•·\-–—:：،,؛;()\[\]{}«»\"'’]+", " ", line)
    line = re.sub(r"\b(19|20)\d{2}\b", " ", line)      # سنة الموسم
    line = re.sub(r"\b\d+\s*(ج|جنيه|سم)?\b", lambda m: m.group(0)
                  if m.group(1) == "سم" else " ", line)
    line = re.sub(r"(?<!\w)ال(شوز|أجز|اجز|كوتشي|هاف|بوت|سليبر|صابوه)(?!\w)",
                  r"\1", line)
    for old, new in NORMALIZE:
        line = re.sub(re.escape(old), new, line, flags=re.I)
    return re.sub(r"\s+", " ", line).strip()


PRAISE_ROOTS = ("شيك", "تحف", "خطير", "ترند", "تريند", "مستورد",
                "مريح", "عملي", "كيوت", "رهيب", "يجنن", "تجنن", "خفيف",
                "قيم", "فاشون", "حريمي", "عصري", "مميز", "يخطف")
PRAISE_PHRASES = ("احدث موديلات الشتاء", "احدث موديلات شتاء",
                  "من اساسيات شياكة الشتاء", "اساسيات شياكة الشتاء",
                  "ع الطبيعه", "على الطبيعه", "في حكايه", "معانا فـ الشتا",
                  "معانا في الشتا", "من اول نظره", "يخطف قلبك",
                  "شياكة الشتاء", "موديلات الشتاء", "في اللبس",
                  "ف اللبس", "فى اللبس", "شغل برندات", "توب كواليتي",
                  "الاكثر مبيعا", "الأكثر مبيعا", "سهل التنسيق",
                  "بشكل مميز", "بشكل مختلف", "بالوان مختلفه",
                  "ألوان اساسية", "الوان اساسية", "تصميم تركي",
                  "ستايل تركي", "موضوع", "استايل", "ستايل")


def _strip_praise(text):
    low = text.lower()
    for brand in ("new balance", "air force", "super star", "miu miu",
                  "christian dior", "birken stock", "سان لوران"):
        low = low.replace(brand, brand.replace(" ", "_"))
    for phrase in PRAISE_PHRASES:
        low = low.replace(phrase, " ")
    for word in sorted(PRAISE, key=len, reverse=True):
        low = re.sub(r"(?<!\w)و?" + re.escape(word) + r"(?!\w)", " ", low)
    # أي كلمة فيها جذر مدح (بصيغ مكررة الحروف) تُحذف كلها
    def _praise_tok(tok):
        collapsed = re.sub(r"(.)\1+", r"\1", tok)
        return any(r in collapsed for r in PRAISE_ROOTS + ("موت", "كواليت", "لبس"))
    low = " ".join(tok for tok in low.split() if not _praise_tok(tok))
    low = re.sub(r"\s+", " ", low).strip(" -")
    # ذيل روابط بلا معنى بعد حذف المدح
    low = re.sub(r"(\s+(و|في|ف|من|ع|على|مع|جدا|اوي|قوي))+$", "", low)
    return low.replace("_", " ").strip()


def _has_type(text):
    low = text.lower()
    return any(re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", low)
               for t in TYPES)


def _has_distinctive(text):
    low = text.lower()
    for t in sorted(TYPES, key=len, reverse=True):
        low = re.sub(r"(?<!\w)" + re.escape(t) + r"(?!\w)", " ", low)
    return (any(d in low for d in DISTINCTIVE)
            or any(re.search(r"(?<!\w)" + re.escape(b) + r"(?!\w)", low)
                   for b in BRANDS))


def _acceptable(name):
    """نوع + مميّز حقيقي، أو نوع محدد وحده (كونفرس/فانس/كروكس/لكلوك)."""
    if not name or len(name.split()) > 6 or not _has_type(name):
        return False
    if _has_distinctive(name):
        return True
    low = name.strip().lower()
    if low in ("كونفرس", "فانس", "كروكس", "سكتشر", "اسكتشر",
               "سكيتشر", "كلوجز", "لكلوك", "اجز", "أجز"):
        return True
    # اسنيكرز هاف: هاف مميّز، أما هاف بوت فنوع واحد لا يكفي وحده
    return bool(re.search(r"(?<!\w)هاف(?!\s+(بوت|بوط))(?!\w)", low)
                and not low.startswith("هاف"))


def _core(cleaned):
    """لب الاسم من سطر طويل: النوع والمميّزات والبراند بس."""
    keep = []
    for tok in cleaned.split():
        low = tok.lower()
        if (any(t in low for t in TYPES)
                or any(d in low for d in DISTINCTIVE)
                or any(b in low for b in BRANDS)):
            if tok not in keep:
                keep.append(tok)
    name = " ".join(keep[:6])
    if name.lower() in ("ugg", "christian dior", "texas", "ysl",
                        "birken stock", "birkenstock"):
        return name  # براند JESSY وحده معتمد عندها
    return name if _acceptable(name) else None


def _candidate_lines(caption):
    lines = []
    for raw in (caption or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        if DATA_LINE.match(line):
            break  # الاسم قبل السعر/المقاس/الكود دائمًا
        lines.append(line)
    return lines


def _is_title(line):
    low = _clean_line(line).lower()
    if not low:
        return True
    if _has_type(low):
        return False  # سطر فيه نوع حذاء سطر اسم، مش عنوان مهما بدأ
    return any(low.startswith(t) or low == t for t in TITLES)


def _name_from_lines(lines, max_lines=6):
    """أول اسم صالح في الأسطر الأولى: سطر نوع عام لا يوقف البحث،
    اللي بعده قد يحمل الاسم الحقيقي (صابوه طبي بعد عنوان عام،
    سليبر ورده بعد سليبر الكريسماس). تفصيلة السطر التالي تُضم إن
    نقص المميّز، وبراند سطر مجاور يُضم لنوع السطر التالي."""
    for i, raw in enumerate(lines[:max_lines]):
        if _is_title(raw):
            continue
        cleaned = _strip_praise(_clean_line(raw))
        if not cleaned:
            continue
        if _has_type(cleaned):
            if _acceptable(cleaned):
                return cleaned
            core = _core(cleaned)
            if core:
                return core
            for nxt in lines[i + 1:i + 3]:
                if DATA_LINE.match(nxt) or _is_title(nxt):
                    continue
                extra = _strip_praise(_clean_line(nxt))
                if extra and _has_distinctive(extra) and not _has_type(extra):
                    joined = f"{cleaned} {extra}"
                    if _acceptable(joined):
                        return joined
                    # سطر وصف طويل: المميّزات منه بس تُضم للنوع
                    marks = [t for t in extra.split()
                             if any(d in t.lower() for d in DISTINCTIVE)]
                    if marks:
                        joined = f"{cleaned} {' '.join(marks[:2])}"
                        if _acceptable(joined):
                            return joined
                break
            continue  # نوع عام: كمّل بحث، والفشل الكلي للذكاء
        if _has_distinctive(cleaned) and i + 1 < len(lines):
            nxt = _strip_praise(_clean_line(lines[i + 1]))
            if _has_type(nxt):
                joined = f"{nxt} {cleaned}"
                if _acceptable(joined):
                    return joined
    return None


def _girly(caption):
    """Girly: بلا أكواد، الاسم حول السعر، والصفة رسمة غالبًا.
    رجالي/أطفال صريح يُستبعد من القاعدة (يروح للذكاء/المراجعة)."""
    low = (caption or "").lower()
    if "رجالي" in low or "for men" in low or "اطفالي" in low \
            or "أطفالي" in low:
        return None
    lines = [l.strip() for l in (caption or "").splitlines() if l.strip()]
    return _name_from_lines(lines, max_lines=6)


def _fatima(caption):
    """Fatima: دفعات «اي قطعه» بلا اسم تُرفض؛ تقييم أول 3 أسطر."""
    if "اي قطعه" in (caption or "") or "أي قطعة" in (caption or ""):
        return None
    # فك التصاق عربي/لاتيني: «كوتش ماركاتGUCCI»
    text = re.sub(r"([؀-ۿ])([A-Za-z])", r"\1 \2", caption or "")
    text = re.sub(r"([A-Za-z])([؀-ۿ])", r"\1 \2", text)
    lines = _candidate_lines(text)
    found = _name_from_lines(lines, max_lines=6)
    if found:
        return found
    best, best_score = None, 0
    for raw in lines[:3]:
        if _is_title(raw):
            continue
        cleaned = _strip_praise(_clean_line(raw))
        if not _has_type(cleaned):
            continue
        score = 1 + (1 if _has_distinctive(cleaned) else 0)
        if score > best_score or (score == best_score and best
                                  and len(cleaned) > len(best)):
            best, best_score = cleaned, score
    return best if best and _acceptable(best) else None


def _kiki(caption):
    """Kiki مختلطة: البراند وحده لا يُقبل أبدًا؛ نوع + صفة فقط،
    ورجالي/أطفالي بالمقاس أو الكلمة خارج القاعدة."""
    low = (caption or "").lower()
    if "رجالي" in low or "men's" in low or "اطفالي" in low \
            or "أطفالي" in low or "بابيه" in low:
        return None
    if re.search(r"4[1-5]\s*[~\-/]\s*4[1-5]", caption or ""):
        return None
    lines = [l for l in _candidate_lines(caption)
             if not _is_title(l)]
    name = _name_from_lines(lines, max_lines=3)
    if name and "لكلوك" in name:
        return name
    return name


def _barbie(caption):
    if "بيتباع" in (caption or ""):
        # سطر مقارنة سعرية لا يُستخرج منه اسم
        caption = "\n".join(l for l in caption.splitlines()
                            if "بيتباع" not in l)
    return _name_from_lines(_candidate_lines(caption))


def _jessy(caption):
    """JESSY: براند القناة وحده اسم معتمد عندها (UGG/CHRISTIAN DIOR)."""
    name = _name_from_lines(_candidate_lines(caption))
    if name:
        return name
    if "texas" in (caption or "").lower():
        for raw in _candidate_lines(caption):
            cleaned = _strip_praise(_clean_line(raw))
            if _has_type(cleaned):
                return f"{cleaned} texas"
    for raw in _candidate_lines(caption)[:3]:
        cleaned = _strip_praise(_clean_line(raw))
        if cleaned.lower() in ("ugg", "christian dior", "texas", "ysl",
                               "birken stock", "birkenstock"):
            return cleaned
    return None


# معرف القناة ← قاعدتها. آخر 100 أظهرت أسماء عند Rose وYoozi أيضًا.
_RULES = {
    1271757778: lambda c: _name_from_lines(_candidate_lines(c)),  # BRAVO
    1468967426: lambda c: _name_from_lines(_candidate_lines(c)),  # PRADA
    1481661851: lambda c: _name_from_lines(_candidate_lines(c)),  # ROMA
    1165094932: _jessy,
    1456958905: lambda c: _name_from_lines(_candidate_lines(c)),  # FARIDA
    1304942207: lambda c: _name_from_lines(_candidate_lines(c)),  # QUEEN
    1280574670: _girly,
    1476695719: _barbie,
    1457815719: lambda c: _name_from_lines(_candidate_lines(c)),  # SHOEZK
    1426191907: _fatima,
    2295499153: _kiki,
    1689562706: lambda c: _name_from_lines(_candidate_lines(c)),  # Yoozi
    1204183785: lambda c: _name_from_lines(_candidate_lines(c)),  # Rose
}


def extract(channel_id, caption):
    """اسم صالح من وصف التاجر بقاعدة قناته، أو None فيروح للذكاء."""
    rule = _RULES.get(int(channel_id)) if channel_id else None
    if rule is None or not (caption or "").strip():
        return None
    try:
        name = rule(caption)
    except Exception:
        return None
    if not name:
        return None
    name = re.sub(r"\s+", " ", name).strip()
    # بوابة أخيرة: لا كود ولا سعر ولا مقاسات في الاسم أبدًا
    if re.search(r"\b(price|size|art|code)\b", name, re.I):
        return None
    if name.lower() in ("ugg", "christian dior", "texas", "ysl",
                        "birken stock", "birkenstock"):
        return name  # براند JESSY وحده معتمد عندها
    return name if _acceptable(name) else None
