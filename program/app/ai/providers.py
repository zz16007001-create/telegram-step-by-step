"""خدمات الذكاء: الأضعف للاسم والقسم، والأقوى للمجمعة وصورة لكل لون.

المفاتيح وأسماء النماذج من إعدادات الهاتف فقط، ولا تُبنى حدود أو
أسماء على تخمين: إن لم تُدخل في الإعدادات فالتحليل متوقف والمراجعة
اليدوية شغالة. من غير بطاقة دفع أبدًا. الخدمات بالتوالي: القوي أولًا
ثم البديل المتختبر، والرد JSON قصير فقط.
"""
import base64
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

from app.config import (BAG_CATS, GOLD_CATS, SHOE_CATS)


class ProviderError(Exception):
    """وقوع خدمة: ضغط أو حد أو رد غير صالح — يتعامل معه الطابور."""


def cats_for(folder):
    return {"احذية": SHOE_CATS, "شنط": BAG_CATS, "دهب": GOLD_CATS}.get(folder, ())


def _post_json(url, payload, headers, timeout=180):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise ProviderError(f"الخدمة ردت {e.code}") from e
    except Exception as e:
        raise ProviderError(str(e)) from e


def _image_part(path):
    data = Path(path).read_bytes()
    return {"inline_data": {"mime_type": "image/jpeg",
                            "data": base64.b64encode(data).decode()}}


def model_id(model):
    """يقبل اسم العرض أو المعرف: «Gemini 3.8 Flash» تصبح
    gemini-3.8-flash، والمعرف الصحيح يبقى كما هو."""
    name = str(model or "").strip().lower()
    name = name.removeprefix("models/")
    return re.sub(r"[\s_]+", "-", name).strip("-")


def _gemini(key, model, parts):
    model = model_id(model)
    if not key or not model:
        raise ProviderError("المفتاح أو اسم النموذج غير مدخل في الإعدادات")
    out = _post_json(
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent",
        {"contents": [{"parts": parts}],
         "generationConfig": {"responseMimeType": "application/json"}},
        {"x-goog-api-key": key})
    try:
        text = out["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)
    except (KeyError, IndexError, TypeError, ValueError) as e:
        raise ProviderError("رد الخدمة غير صالح") from e


def _openrouter(key, model, prompt, image_paths):
    """الخدمة البديلة بالتوالي بعد القوي، بنفس الرد القصير."""
    if not key or not model:
        raise ProviderError("مفتاح البديل أو نموذجه غير مدخل في الإعدادات")
    content = [{"type": "text", "text": prompt}]
    for path in image_paths:
        b64 = base64.b64encode(Path(path).read_bytes()).decode()
        content.append({"type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})
    out = _post_json(
        "https://openrouter.ai/api/v1/chat/completions",
        {"model": model, "messages": [{"role": "user", "content": content}]},
        {"Authorization": f"Bearer {key}"})
    try:
        text = out["choices"][0]["message"]["content"]
        return json.loads(text[text.index("{"):text.rindex("}") + 1])
    except (KeyError, IndexError, TypeError, ValueError) as e:
        raise ProviderError("رد البديل غير صالح") from e


# ---------- مهمة الأضعف: الاسم والقسم، صورة 256 واحدة لكل موديل ----------

def name_category(settings, items):
    """items: [{key, folder, caption, image256}] — يرجع {key:{name,category}}.
    سعر الموقع لا يُرسل للخدمة أبدًا."""
    prompt = (
        "لكل موديل مرقم: حدد اسم الموديل وقسمه الداخلي من صورته ونص التاجر. "
        "الأحذية أقسامها: " + "، ".join(SHOE_CATS) + ". الشنط: " +
        "، ".join(BAG_CATS) + ". الدهب: " + "، ".join(GOLD_CATS) +
        ". الاسم من وصف التاجر إن وجد وإلا من الصورة، قصير وواضح. "
        "رد JSON فقط: {\"results\":[{\"n\":1,\"name\":\"...\",\"category\":\"...\"}]}")
    parts = [{"text": prompt}]
    for i, item in enumerate(items, 1):
        parts.append({"text": f"موديل {i} ({item['folder']}) نص التاجر:\n"
                              f"{item.get('caption') or ''}"})
        if item.get("image256"):
            parts.append(_image_part(item["image256"]))
    out = _gemini(settings.get("gemini_key"), settings.get("light_model"), parts)
    result = {}
    for row in out.get("results", []):
        try:
            item = items[int(row["n"]) - 1]
        except (KeyError, IndexError, TypeError, ValueError):
            continue
        cat = str(row.get("category") or "").strip()
        result[item["key"]] = {
            "name": str(row.get("name") or "").strip(),
            "category": cat if cat in cats_for(item["folder"]) else ""}
    return result


# ---------- مهمة الأقوى: المجمعة وصورة واحدة لكل لون، بلا تسمية ----------

def combined_keep(settings, items, backup=False):
    """items: [{key, images800:[...]}] أحذية وشنط فقط. يرجع
    {key:{combined:[أرقام صور], keep:[أرقام صور]}} ترقيم من 1 داخل الموديل."""
    prompt = (
        "لكل موديل مرقم صوره مرقمة داخله من 1. حدد الصور المجمعة اللي فيها "
        "كل الألوان أو أكثر من لونين أو كولاج، واختار صورة واحدة واضحة لكل "
        "لون من الصور المنفردة. فردتين نفس اللون مش مجمعة، والمنتج اللي "
        "تصميمه بلونين شكل واحد مش مجمعة. ما تسميش الألوان. "
        "رد JSON فقط: {\"results\":[{\"n\":1,\"combined\":[1],\"keep\":[2,3]}]}")
    if backup:
        paths, lines = [], [prompt]
        for i, item in enumerate(items, 1):
            lines.append(f"موديل {i}: صوره {len(item['images800'])} بالترتيب التالي")
            paths.extend(item["images800"])
        out = _openrouter(settings.get("backup_key"),
                          settings.get("backup_model"),
                          "\n".join(lines), paths)
    else:
        parts = [{"text": prompt}]
        for i, item in enumerate(items, 1):
            parts.append({"text": f"موديل {i}:"})
            for j, path in enumerate(item["images800"], 1):
                parts.append({"text": f"صورة {j}"})
                parts.append(_image_part(path))
        out = _gemini(settings.get("gemini_key"),
                      settings.get("strong_model"), parts)
    result = {}
    for row in out.get("results", []):
        try:
            item = items[int(row["n"]) - 1]
            total = len(item["images800"])
            clean = lambda xs: sorted({int(x) for x in xs or []
                                       if 1 <= int(x) <= total})
            result[item["key"]] = {"combined": clean(row.get("combined")),
                                   "keep": clean(row.get("keep"))}
        except (KeyError, IndexError, TypeError, ValueError):
            continue
    return result
