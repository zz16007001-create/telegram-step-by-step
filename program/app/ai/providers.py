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


def _clean_error(text, secrets=()):
    """رسالة خطأ الخدمة كما هي تقريبًا، من غير أي مفتاح أبدًا."""
    text = str(text or "").strip()
    for secret in secrets:
        if secret:
            text = text.replace(str(secret), "[مفتاح محذوف]")
    text = re.sub(r"AIza[0-9A-Za-z_-]{10,}", "[مفتاح محذوف]", text)
    text = re.sub(r"(?i)(bearer\s+)[0-9A-Za-z._-]+", r"\1[محذوف]", text)
    text = re.sub(r"(?i)(api[_-]?key[=:\s]+)[0-9A-Za-z._-]+",
                  r"\1[محذوف]", text)
    return " ".join(text.split())[:600]


def _http_error(e, secrets=()):
    """يقرأ جسم رد الخطأ: السبب الحقيقي (نموذج غير موجود/مفتاح/حد)
    كان بيضيع ويتبقى رقم الحالة بس، فما كانش يعرف الخطأ فين."""
    raw = ""
    try:
        raw = e.read().decode("utf-8", "replace")
    except Exception:
        pass
    detail = ""
    try:
        body = json.loads(raw)
        err = body.get("error") if isinstance(body, dict) else None
        if isinstance(err, dict):
            detail = err.get("message") or err.get("status") or ""
            if err.get("status") and err.get("message"):
                detail = f"{err['status']}: {err['message']}"
        elif isinstance(err, str):
            detail = err
        elif isinstance(body, dict):
            detail = body.get("message") or ""
    except (ValueError, TypeError):
        detail = raw
    detail = _clean_error(detail, secrets)
    return f"الخدمة ردت {e.code}" + (f": {detail}" if detail else "")


def _post_json(url, payload, headers, timeout=180, secrets=()):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise ProviderError(_http_error(e, secrets)) from e
    except Exception as e:
        raise ProviderError(_clean_error(e, secrets) or
                            "تعذر الاتصال بالخدمة") from e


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
        {"x-goog-api-key": key}, secrets=(key,))
    try:
        text = out["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)
    except (KeyError, IndexError, TypeError, ValueError) as e:
        hint = ""
        if isinstance(out, dict):
            feedback = out.get("promptFeedback") or {}
            hint = feedback.get("blockReason") or ""
            cands = out.get("candidates") or []
            if cands and isinstance(cands[0], dict):
                hint = hint or cands[0].get("finishReason") or ""
        raise ProviderError("رد الخدمة غير صالح" +
                            (f": {_clean_error(hint, (key,))}" if hint else "")) from e


def _chat_json(url, key, model, prompt, image_paths, label, secrets=()):
    """طلب محادثة بصور ورد JSON قصير — مشترك بين البديلتين."""
    content = [{"type": "text", "text": prompt}]
    for path in image_paths:
        b64 = base64.b64encode(Path(path).read_bytes()).decode()
        content.append({"type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})
    out = _post_json(
        url,
        {"model": model, "messages": [{"role": "user", "content": content}]},
        {"Authorization": f"Bearer {key}"}, secrets=(key, *secrets))
    try:
        text = out["choices"][0]["message"]["content"]
        return json.loads(text[text.index("{"):text.rindex("}") + 1])
    except (KeyError, IndexError, TypeError, ValueError) as e:
        hint = ""
        if isinstance(out, dict) and isinstance(out.get("error"), dict):
            hint = out["error"].get("message") or ""
        raise ProviderError(f"رد {label} غير صالح" +
                            (f": {_clean_error(hint, (key, *secrets))}"
                             if hint else "")) from e


def _openrouter(key, model, prompt, image_paths):
    """البديلة التانية بالتوالي بعد كلاودفلير، بنفس الرد القصير."""
    if not key or not model:
        raise ProviderError("مفتاح البديل أو نموذجه غير مدخل في الإعدادات")
    return _chat_json("https://openrouter.ai/api/v1/chat/completions",
                      key, model, prompt, image_paths, "البديل")


def _cloudflare(settings, prompt, image_paths):
    """كلاودفلير البديلة بتاعته: معرف الحساب ورمز الوصول واسم النموذج
    من إعدادات هاتفه فقط، وحصتها على حسابه هو مش مشتركة."""
    account = str(settings.get("cf_account_id") or "").strip()
    token = str(settings.get("cf_token") or "").strip()
    model = str(settings.get("cf_model") or "").strip()
    missing = [name for name, value in
               (("معرف حساب كلاودفلير", account),
                ("رمز وصول كلاودفلير", token),
                ("اسم نموذج كلاودفلير", model)) if not value]
    if missing:
        raise ProviderError("ناقص في الإعدادات: " + " و".join(missing))
    return _chat_json(
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{account}/ai/v1/chat/completions",
        token, model, prompt, image_paths, "كلاودفلير",
        secrets=(account,))


def _second_configured(settings):
    # نموذج يبدأ بـ@cf/ ده كلاودفلير، لو اتحط في خانة البديلة التانية
    # بالغلط ما يتبعتش لأوبن راوتر أبدًا.
    model = str(settings.get("backup_model") or "").strip()
    return bool(settings.get("backup_key")) and bool(model) \
        and not model.startswith("@cf/")


def _cf_configured(settings):
    return any(str(settings.get(f) or "").strip()
               for f in ("cf_account_id", "cf_token", "cf_model"))


# ---------- مهمة الأضعف: الاسم والقسم، صورة 256 واحدة لكل موديل ----------

def name_category(settings, items):
    """items: [{key, folder, image256}] — يرجع {key:{name,category}}.
    الاسم والقسم من الصورة فقط: الكابشن لا يُرسل أصلًا حتى لا يلتقط
    النموذج كودًا أو سعرًا مكان الاسم، وسعر الموقع لا يُرسل أبدًا."""
    prompt = (
        "لكل موديل مرقم: حدد اسم الموديل وقسمه الداخلي من صورته فقط. "
        "الأحذية أقسامها: " + "، ".join(SHOE_CATS) + ". الشنط: " +
        "، ".join(BAG_CATS) + ". الدهب: " + "، ".join(GOLD_CATS) +
        ". الاسم من شكل المنتج في الصورة، قصير وواضح، ولا يكون كودًا "
        "أو رقمًا أو سعرًا. "
        "رد JSON فقط: {\"results\":[{\"n\":1,\"name\":\"...\",\"category\":\"...\"}]}")
    parts = [{"text": prompt}]
    for i, item in enumerate(items, 1):
        parts.append({"text": f"موديل {i} ({item['folder']}):"})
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
        prompt_text = "\n".join(lines)
        if _cf_configured(settings):
            try:
                out = _cloudflare(settings, prompt_text, paths)
            except ProviderError as cf_error:
                if not _second_configured(settings):
                    raise
                try:
                    out = _openrouter(settings.get("backup_key"),
                                      settings.get("backup_model"),
                                      prompt_text, paths)
                except ProviderError as or_error:
                    raise ProviderError(
                        f"كلاودفلير: {cf_error}؛ البديلة التانية: "
                        f"{or_error}") from or_error
        else:
            out = _openrouter(settings.get("backup_key"),
                              settings.get("backup_model"),
                              prompt_text, paths)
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


def test_connection(settings):
    """اختبار صريح من المزيد: طلب نصي صغير لكل نموذج، والنتيجة
    بالسبب الحقيقي عند الوقوع ومن غير عرض المفتاح. يرجع سطورًا للعرض."""
    lines = []
    for label, field in (("الأضعف — الاسم والقسم", "light_model"),
                         ("الأقوى — المجمعة وصورة لكل لون", "strong_model")):
        model = settings.get(field) or ""
        try:
            _gemini(settings.get("gemini_key"), model,
                    [{"text": 'رد JSON فقط: {"results": []}'}])
            lines.append(f"{label}: شغال ({model_id(model)})")
        except ProviderError as e:
            lines.append(f"{label}: وقع ({model_id(model) or 'من غير اسم'}) — {e}")
    if _cf_configured(settings):
        try:
            _cloudflare(settings, 'رد JSON فقط: {"results": []}', [])
            lines.append("كلاودفلير — البديلة بتاعتك: شغالة")
        except ProviderError as e:
            lines.append(f"كلاودفلير — البديلة بتاعتك: وقعت — {e}")
    if _second_configured(settings):
        try:
            _openrouter(settings.get("backup_key"),
                        settings.get("backup_model"),
                        'رد JSON فقط: {"results": []}', [])
            lines.append("البديلة التانية: شغالة")
        except ProviderError as e:
            lines.append(f"البديلة التانية: وقعت — {e}")
    return lines
