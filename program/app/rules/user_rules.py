"""قواعد صاحب البرنامج المضافة من هاتفه — قالب خانات واحد لكل القنوات.

يلزق شكل التاجر نسخًا ولصقًا في خانة كل بيان (سعر/كود/مقاسات، والدهب
سعر فقط)، والخانة الفاضية معناها لا بيان. البرنامج يبدّل القيمة في الشكل
الملزوق بعلامة متغيرة ويثبّت الكلام حولها، ويضيف كل خانة قاعدة في قسم
بيانها عند قناتها وحدها، آخر طبقة دائمًا فلا تسبق القديم ولا تكسره.
كل سطر في الخانة شكل مستقل (سعران = سطران).
"""
import re
import time

from app.config import DATA
from app.core.storage import JsonStore
from app.rules.engine import apply_rules, load_rules

STORE = JsonStore(DATA / "user-rules.json", [])
FIELDS = ("price", "code", "sizes")
FIELD_AR = {"price": "السعر", "code": "الكود", "sizes": "المقاسات"}

_NUM = r"[0-9٠-٩]+(?:[.,][0-9٠-٩]+)?"
_CODE_TOKEN = r"[A-Za-z0-9٠-٩]+(?:[-/][A-Za-z0-9٠-٩]+)*"


def _flexible(text):
    """يثبّت كلام التاجر مع مرونة المسافات والنقطتين وحالة الحروف."""
    out = []
    for ch in text:
        if ch.isspace():
            out.append(r"\s*")
        elif ch in ":/":
            out.append(r"\s*[:/]?\s*")
        else:
            out.append(re.escape(ch))
    return "".join(out)


def compile_shape(field, shape):
    """شكل ملزوق واحد -> نمط. يرفع ValueError برسالة واضحة عند النقص."""
    shape = (shape or "").strip()
    if not shape:
        return None
    if field == "price":
        nums = list(re.finditer(_NUM, shape))
        if not nums:
            raise ValueError("خانة السعر: الزق الشكل وفيه الرقم زي ما التاجر كاتبه")
        m = nums[-1]
        label = shape[:m.start()] + shape[m.end():]
        if not re.search(r"[^\d\s:/٠-٩]", label):
            raise ValueError("خانة السعر: لازم كلمة التاجر جنب الرقم، الرقم لوحده يلقط أي رقم")
        pattern = (_flexible(shape[:m.start()])
                   + r"(?P<value>" + _NUM + r")"
                   + _flexible(shape[m.end():]))
    elif field == "code":
        toks = list(re.finditer(_CODE_TOKEN, shape))
        if not toks:
            raise ValueError("خانة الكود: الزق الشكل وفيه الكود زي ما التاجر كاتبه")
        m = toks[-1]
        label = shape[:m.start()]
        if not re.search(r"[^\d\s:/٠-٩]", label):
            raise ValueError("خانة الكود: لازم كلمة التاجر قبل الكود، الكود لوحده يلقط أي رقم")
        pattern = _flexible(label) + r"(?P<code>" + _CODE_TOKEN + r")(?![A-Za-z0-9٠-٩])"
    elif field == "sizes":
        nums = list(re.finditer(r"[0-9٠-٩]{2}", shape))
        if len(nums) >= 2:
            first, last = nums[0], nums[-1]
            pattern = (_flexible(shape[:first.start()])
                       + r"(?P<lo>[0-9٠-٩]{2})"
                       + r"[^\d٠-٩]{0,6}?"
                       + r"(?P<hi>[0-9٠-٩]{2})"
                       + _flexible(shape[last.end():]))
        elif len(nums) == 1:
            m = nums[0]
            pattern = (_flexible(shape[:m.start()])
                       + r"(?P<sizes>[0-9٠-٩]{2}(?:[^\d٠-٩]{1,3}[0-9٠-٩]{2})*)"
                       + _flexible(shape[m.end():]))
        else:
            raise ValueError("خانة المقاسات: الزق الشكل وفيه المقاسات زي ما التاجر كاتبها")
    else:
        raise ValueError("بيان غير معروف")
    re.compile(pattern, re.IGNORECASE)  # تحقق فوري من سلامة النمط
    return pattern


def build_rules(channel_id, folder, shapes):
    """shapes: {field: نص الخانة} -> قائمة قواعد جاهزة للحفظ (بلا حفظ)."""
    rules = []
    for field in FIELDS:
        if folder == "دهب" and field != "price":
            continue
        for line in (shapes.get(field) or "").splitlines():
            if not line.strip():
                continue
            rules.append({
                "id": f"user_{int(time.time() * 1000)}_{len(rules)}",
                "channel_id": int(channel_id), "field": field,
                "shape": line.strip(),
                "pattern": compile_shape(field, line),
                "role": None, "created_at": int(time.time()),
            })
    if not rules:
        raise ValueError("املأ خانة واحدة على الأقل بشكل التاجر")
    return rules


def try_rules(channel, caption, shapes):
    """يجرّب القاعدة الجديدة على الموديل الحالي قبل الحفظ ويرجع العرض."""
    rules = build_rules(channel.id, channel.folder, shapes)
    _, channels = load_rules(user_rules=STORE.read() + rules)
    result = apply_rules(channels[channel.id], caption)
    return rules, result


def save_rules(rules):
    return STORE.update(lambda cur: cur + rules)


def list_rules(channel_id=None):
    rules = STORE.read()
    if channel_id is not None:
        rules = [r for r in rules if int(r["channel_id"]) == int(channel_id)]
    return rules


def delete_rule(rule_id):
    before = STORE.read()
    after = [r for r in before if r["id"] != rule_id]
    if len(after) != len(before):
        STORE.write(after)
        return True
    return False
