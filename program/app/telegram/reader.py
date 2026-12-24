"""قراءة تيليجرام لبرنامج اختبار القواعد — قراءة فقط تمامًا.

لا إرسال ولا انضمام ولا تعليم كمقروء ولا تعديل أي بيانات.
فولدرات المتابعة فقط: احذية/شنط/دهب، والقنوات الـ88 في ملف القواعد فقط.
ربط الصور بالنص المكمل بحسب بنية القناة في القواعد:
- كابشن على ألبوم/صورة: صور نفس الألبوم هي صور الموديل.
- نص مكمل وحده: يختم كتلة الصور قبله منذ النص السابق (أحذية/دهب).
- ألبوم بلا كابشن قبل ألبوم مكبشن في الشنط/الدهب: حدوده تراجَع ولا يُدمج صامتًا.
- نص مستبعد بالقواعد (فاصل/إيموجي/إعلان): يظهر مستبعدًا ولا يسرق صورًا.
"""
import asyncio
import json
import sys
import threading
from datetime import datetime, timedelta, timezone

from app.config import DATA, FOLDERS, THUMBS
from app.rules.engine import apply_rules, generic_channel, load_rules
ACCESS_FILE = DATA / "access.json"
_lock = threading.Lock()  # اتصال واحد في المرة — لا مزاحمة جلسات


# ---------- تجميع الرسائل إلى موديلات (نقي، قابل للاختبار) ----------

def _is_excluded_text(ch, text):
    return apply_rules(ch, text)["status"] == "excluded"


def group_models(ch, msgs):
    """msgs: رسائل مرتبة من الأقدم للأحدث، لكل رسالة: id, text,
    grouped_id, has_photo, has_media, date. يرجع قائمة موديلات."""
    # طيّ الألبومات في وحدات
    units, albums = [], {}
    for m in msgs:
        gid = m.get("grouped_id")
        if gid:
            albums.setdefault(gid, []).append(m)
        elif (m.get("text") or "").strip() or m.get("has_photo") or m.get("has_media"):
            units.append([m])
    for gid, ms in albums.items():
        units.append(sorted(ms, key=lambda x: x["id"]))
    units.sort(key=lambda ms: ms[0]["id"])

    models, pending = [], []  # pending: صور/وسائط بلا كابشن تنتظر نصها المكمل

    def flush_pending(reason):
        if pending:
            models.append({"caption": "", "caption_msg_id": None,
                           "photo_msg_ids": [p["id"] for p in pending if p.get("has_photo")],
                           "media_count": len(pending),
                           "date": pending[-1].get("date"),
                           "grouping_reason": reason})
            pending.clear()

    for ms in units:
        texts = [m for m in ms if (m.get("text") or "").strip()]
        photos = [m for m in ms if m.get("has_photo")]
        media = [m for m in ms if m.get("has_photo") or m.get("has_media")]
        if texts:
            cap = texts[0]
            text = cap["text"].strip()
            if _is_excluded_text(ch, text) and not photos:
                flush_pending("صور بلا نص مكمل قبل فاصل/نص مستبعد — مراجعة")
                models.append({"caption": text, "caption_msg_id": cap["id"],
                               "photo_msg_ids": [], "media_count": 0,
                               "date": cap.get("date"), "grouping_reason": None})
                continue
            if photos or media:
                # كابشن على الألبوم/الصورة نفسها
                if pending:
                    if ch.folder == "احذية":
                        photos = [p for p in pending if p.get("has_photo")] + photos
                        media = list(pending) + media
                        pending.clear()
                    else:
                        flush_pending("ألبوم بلا كابشن قبل كابشن مكبشن — حدوده تراجَع بحسب قواعد القناة")
                models.append({"caption": text, "caption_msg_id": cap["id"],
                               "photo_msg_ids": [p["id"] for p in photos],
                               "media_count": len(media),
                               "date": cap.get("date"), "grouping_reason": None})
            else:
                # نص مكمل وحده يختم كتلة الصور قبله
                models.append({"caption": text, "caption_msg_id": cap["id"],
                               "photo_msg_ids": [p["id"] for p in pending if p.get("has_photo")],
                               "media_count": len(pending),
                               "date": cap.get("date"), "grouping_reason": None})
                pending.clear()
        elif media:
            pending.extend(media)
    flush_pending("صور أحدث بلا نص مكمل بعد — موديل لم يكتمل أو حدوده تراجَع")
    return models


def _parse_date(value):
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def evaluate_models(ch, msgs, since=None, until=None):
    """تجميع + تطبيق القواعد لكل موديلات المدة، الأحدث أولًا.

    لا سقف بعدد بوستات أو موديلات: الحكم للنطاق الزمني فقط،
    من `since` شاملًا إلى `until` غير شامل، فلا يتكرر بوست على
    حدّ دفعتين. رسائل قبل الحدّ قد تُمرَّر سياقًا لربط صور موديل
    كابشنه داخل المدة، وموديلاتها نفسها لا تظهر.
    """
    models = group_models(ch, msgs)
    since = _parse_date(since) if since is not None else None
    until = _parse_date(until) if until is not None else None
    out = []
    for model in models:
        if since is not None or until is not None:
            when = _parse_date(model.get("date"))
            if when is None or (since is not None and when < since) or \
                    (until is not None and when >= until):
                continue
        r = apply_rules(ch, model["caption"])
        if model.get("grouping_reason") and r["status"] != "excluded":
            r["reasons"] = [model["grouping_reason"]] + r["reasons"]
            r["status"] = "review"
        msg_id = model["caption_msg_id"] or (
            model["photo_msg_ids"][-1] if model["photo_msg_ids"] else None)
        out.append({**model, **r, "msg_id": msg_id, "channel_id": ch.id,
                    "channel_name": ch.name, "folder": ch.folder,
                    "key": f"{ch.id}:{msg_id}",
                    "link": ch.post_link(msg_id) if msg_id else None,
                    "thumb_msg_id": model["photo_msg_ids"][0] if model["photo_msg_ids"] else None})
    return list(reversed(out))


# ---------- اتصال تيليجرام (قراءة فقط) ----------

async def _folder_channels(client):
    from telethon.tl.functions.messages import GetDialogFiltersRequest
    res = await client(GetDialogFiltersRequest())
    out = {}
    for f in getattr(res, "filters", res):
        title = getattr(getattr(f, "title", None), "text", None) or getattr(f, "title", "")
        if title in FOLDERS:
            ids = []
            for peer in getattr(f, "include_peers", []) or []:
                cid = getattr(peer, "channel_id", None) or getattr(peer, "chat_id", None)
                if cid:
                    ids.append(int(cid))
            out[title] = ids
    return out


async def _check_access(client, channels):
    """يتحقق من وصول الحساب لكل قناة من الـ88: في فولدرها؟ كيانها معروف؟"""
    folders = await _folder_channels(client)
    wanted = set(channels)
    entities = {}
    async for d in client.iter_dialogs():
        eid = getattr(d.entity, "id", None)
        if eid in wanted:
            entities[int(eid)] = d.entity
        if len(entities) == len(wanted):
            break
    status = {}
    for cid, ch in channels.items():
        in_folder = cid in folders.get(ch.folder, [])
        reachable = cid in entities
        status[str(cid)] = {
            "in_folder": in_folder, "reachable": reachable,
            "ok": bool(in_folder and reachable),
            "note": ("موجودة في فولدرها ويمكن الوصول لها" if in_folder and reachable else
                     "في القواعد لكن غير موجودة في فولدر " + ch.folder if reachable else
                     "غير ظاهرة في محادثات الحساب — لا وصول"),
        }
    extra = {f: [i for i in ids if i not in channels] for f, ids in folders.items()}
    return {"checked_at": datetime.now(timezone.utc).isoformat(),
            "folders": {f: len(ids) for f, ids in folders.items()},
            "extra_in_folders": {f: len(v) for f, v in extra.items()},
            "channels": status}


def check_access():
    """تحقق حي من القنوات الـ88 وحفظ النتيجة محليًا. قراءة فقط."""
    with _lock:
        return asyncio.run(_check_access_async())


async def _check_access_async():
    from app.telegram.client import get_client
    _, channels = load_rules()
    client = get_client()
    await client.connect()
    try:
        if not await client.is_user_authorized():
            raise RuntimeError("غير مسجل الدخول — شغّل أمر login أولًا")
        result = await _check_access(client, channels)
    finally:
        await client.disconnect()
    ACCESS_FILE.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    return result



THUMB_MAX_PX = 600  # حد صورة المعاينة الأقصى بقرار صاحب البرنامج


def _thumb_choice(msg):
    """أصغر عينة تصل لحد 600px أو تتجاوزه (تُصغَّر بعد التنزيل لحد
    600)، وإن لم توجد فأكبر عينة متاحة — لا نكتفي بأصغر عينة موجودة
    ولا ننزّل الأصلية الكاملة."""
    photo = getattr(msg, "photo", None)
    sizes = list(getattr(photo, "sizes", []) or []) if photo else []
    cands = []
    for sz in sizes:
        typ = str(getattr(sz, "type", "") or "")
        if typ not in ("s", "m", "x", "y", "w"):
            continue
        dim = max(int(getattr(sz, "w", 0) or 0), int(getattr(sz, "h", 0) or 0))
        if dim:
            cands.append((dim, sz))
    if not cands:
        return "x" if photo else None
    big_enough = [c for c in cands if c[0] >= THUMB_MAX_PX]
    if big_enough:
        return min(big_enough, key=lambda c: c[0])[1]
    return max(cands, key=lambda c: c[0])[1]


def _jpeg_dim(path):
    """أبعاد JPEG من ترويستها بلا مكتبات، أو None."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            return None
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h = int.from_bytes(data[i + 5:i + 7], "big")
            w = int.from_bytes(data[i + 7:i + 9], "big")
            return max(w, h)
        length = int.from_bytes(data[i + 2:i + 4], "big")
        if length < 2:
            return None
        i += 2 + length
    return None


def _shrink_thumb(path, max_px=THUMB_MAX_PX):
    """يصغّر صورة المعاينة لحد max_px كأقصى ضلع. يرجع True لو بقت
    في الحد، وFalse لو أكبر ومكتبة التصغير غير متاحة على الهاتف."""
    dim = _jpeg_dim(path)
    if dim is not None and dim <= max_px:
        return True
    try:
        from PIL import Image
    except ImportError:
        return dim is not None and dim <= max_px
    try:
        with Image.open(path) as img:
            img = img.convert("RGB")
            img.thumbnail((max_px, max_px))
            img.save(path, "JPEG", quality=82, optimize=True)
    except Exception:
        return False
    dim = _jpeg_dim(path)
    return dim is not None and dim <= max_px


async def _download_thumb(client, ch, model, by_id):
    """صورة مصغرة واحدة لكل موديل، آخرها 600، ولا تُنزَّل لو موجودة."""
    model["thumb_file"] = None
    tid = model.get("thumb_msg_id")
    if not tid or tid not in by_id:
        return
    THUMBS.mkdir(parents=True, exist_ok=True)
    name = f"{ch.id}_{tid}_600.jpg"
    path = THUMBS / name
    if not path.exists():
        choice = _thumb_choice(by_id[tid])
        if choice is not None:
            try:
                await client.download_media(by_id[tid], file=str(path),
                                            thumb=choice)
                if path.exists() and not _shrink_thumb(path):
                    await client.download_media(by_id[tid], file=str(path),
                                                thumb="m")
                    _shrink_thumb(path)
            except Exception:
                path.unlink(missing_ok=True)
    if path.exists() and path.stat().st_size > 0:
        model["thumb_file"] = name


async def _fetch_channel(client, ch, entity, since, until=None,
                         after_id=None, stop_event=None):
    """بوستات قناة واحدة داخل النطاق، أو ما بعد آخر بوست محفوظ.

    مع after_id نقف بعد سياق صغير ورا آخر بوست، فلا تُقرأ مدة
    الأيام كلها من الأول ولا تُستهلك بياناتها تاني. السياق الصغير
    يربط صور موديل نصه بعد الحد، ويلقط تعديلًا قريبًا.
    """
    since = _parse_date(since)
    until = _parse_date(until) if until is not None else None
    raw, context = [], 0
    async for m in client.iter_messages(entity, offset_date=until):
        if stop_event is not None and stop_event.is_set():
            return None  # وقف في النص: لا تُحفظ قناة ناقصة
        raw.append(m)
        when = _parse_date(getattr(m, "date", None))
        if after_id and m.id <= after_id:
            context += 1
            if context >= 30:
                break
        elif when is not None and since is not None and when < since:
            context += 1
            if context >= 30:
                break
    msgs = [{
        "id": m.id, "text": m.message or "",
        "grouped_id": getattr(m, "grouped_id", None),
        "has_photo": bool(getattr(m, "photo", None)),
        "has_media": bool(getattr(m, "media", None)),
        "date": m.date.isoformat() if getattr(m, "date", None) else None,
        "_msg": m,
    } for m in reversed(raw)]
    # في التكملة من آخر بوست، حدّ البداية الزمني يفلتر المعروض عند
    # الدمج في الكاش؛ هنا نرجع الجديد وسياقه القريب للدمج بلا تكرار.
    models = evaluate_models(ch, msgs, since=None if after_id else since,
                             until=until)
    by_id = {m["id"]: m["_msg"] for m in msgs}
    for model in models:
        await _download_thumb(client, ch, model, by_id)
    newest = raw[0] if raw else None
    return {"channel": ch, "models": models,
            "last_msg_id": newest.id if newest else after_id,
            "last_date": (newest.date.isoformat()
                          if newest is not None
                          and getattr(newest, "date", None) else None)}


async def _fetch_many_async(requests, on_channel=None, stop_event=None):
    """تحديث قنوات كتير باتصال تيليجرام واحد وفحص فولدرات مرة واحدة.

    requests: [{channel_id, since, until, after_id}]. on_channel(cid,
    result_or_error) تُنادى بعد كل قناة فتُحفظ وتتقدم الحالة فورًا.
    القنوات الزيادة في فولدرات المتابعة تُكتشف وتُرجع لتحذير صاحب
    البرنامج، وتُقرأ بقواعد عامة حذرة لو اختار تحديثها.
    """
    from app.telegram.client import get_client
    _, channels = load_rules()
    client = get_client()
    await client.connect()
    discovered = []
    try:
        if not await client.is_user_authorized():
            raise RuntimeError("غير مسجل الدخول — شغّل أمر login أولًا")
        folders = await _folder_channels(client)
        entities = {}
        async for d in client.iter_dialogs():
            eid = getattr(d.entity, "id", None)
            if eid:
                entities[int(eid)] = d.entity
        for folder, ids in folders.items():
            for cid in ids:
                if cid in channels:
                    continue
                entity = entities.get(cid)
                name = (getattr(entity, "title", None)
                        or getattr(entity, "first_name", None) or str(cid))
                username = getattr(entity, "username", None)
                discovered.append({"id": int(cid), "name": name,
                                   "folder": folder,
                                   "username": username})
                channels[int(cid)] = generic_channel(
                    cid, name, folder, username)
        for req in requests:
            if stop_event is not None and stop_event.is_set():
                break
            cid = int(req["channel_id"])
            ch = channels.get(cid)
            try:
                if ch is None:
                    raise ValueError("قناة خارج فولدرات المتابعة — لا تُقرأ")
                if cid not in folders.get(ch.folder, []):
                    raise RuntimeError(
                        f"القناة غير موجودة في فولدر {ch.folder} "
                        "على الحساب — لا تُقرأ")
                entity = entities.get(cid)
                if entity is None:
                    raise RuntimeError("لا وصول للقناة في محادثات الحساب")
                result = await _fetch_channel(
                    client, ch, entity, req.get("since"), req.get("until"),
                    after_id=req.get("after_id"), stop_event=stop_event)
                if result is None:
                    break
                result["discovered"] = discovered
                if on_channel:
                    on_channel(cid, result)
            except Exception as e:  # قناة فاشلة لا توقف الباقي
                if on_channel:
                    on_channel(cid, e)
        return {"discovered": discovered}
    finally:
        await client.disconnect()


def fetch_many(requests, on_channel=None, stop_event=None):
    with _lock:
        return asyncio.run(_fetch_many_async(
            requests, on_channel=on_channel, stop_event=stop_event))


async def _fetch_models_async(channel_id, since, until=None):
    result = {}

    def collect(cid, value):
        result[cid] = value

    await _fetch_many_async(
        [{"channel_id": int(channel_id), "since": since, "until": until}],
        on_channel=collect)
    value = result.get(int(channel_id))
    if isinstance(value, Exception):
        raise value
    if value is None:
        raise RuntimeError("تعذر جلب القناة")
    return value["channel"], value["models"]


def fetch_models(channel_id, days=1):
    """معاينة: آخر عدد أيام من دلوقتي."""
    from app.config import MAX_REFRESH_DAYS
    try:
        days = max(1, min(MAX_REFRESH_DAYS, int(days)))
    except (TypeError, ValueError):
        days = 1
    since = datetime.now(timezone.utc) - timedelta(days=days)
    with _lock:
        return asyncio.run(_fetch_models_async(channel_id, since))


def fetch_window(channel_id, since, until):
    """digest: نطاق دفعة محدد بس، من ميعاد لميعاد."""
    with _lock:
        return asyncio.run(_fetch_models_async(channel_id, since, until))


async def _fetch_originals_async(model):
    """يجيب صور الموديل المختار بحجمها الأصلي من تيليجرام، ويعمل نسخة
    تحليل 800 ونسخة 256 مرتبطة كل واحدة بأصلها برقمه، فالمراجعة والرفع
    على نفس الصورة بلا استبدال. يرجع قائمة صور مرتبة."""
    from app.config import ORIGINALS
    from app.telegram.client import get_client
    _, channels = load_rules()
    ch = channels.get(int(model["channel_id"]))
    if ch is None:
        raise ValueError("قناة خارج فولدرات المتابعة — لا تُقرأ")
    folder = ORIGINALS / model["key"].replace(":", "_")
    folder.mkdir(parents=True, exist_ok=True)
    photos = []
    client = get_client()
    await client.connect()
    try:
        if not await client.is_user_authorized():
            raise RuntimeError("غير مسجل الدخول — شغّل أمر login أولًا")
        entity = None
        async for d in client.iter_dialogs():
            if getattr(d.entity, "id", None) == ch.id:
                entity = d.entity
                break
        if entity is None:
            raise RuntimeError("لا وصول للقناة")
        for i, msg_id in enumerate(model.get("photo_msg_ids") or [], 1):
            orig = folder / f"{i:02d}-orig.jpg"
            if not orig.exists() or orig.stat().st_size == 0:
                msg = await client.get_messages(entity, ids=int(msg_id))
                if msg is None:
                    continue
                await client.download_media(msg, file=str(orig))
            if not orig.exists() or orig.stat().st_size == 0:
                continue
            entry = {"i": i, "msg_id": int(msg_id),
                     "orig": str(orig.relative_to(ORIGINALS))}
            for px in (800, 256):
                copy = folder / f"{i:02d}-{px}.jpg"
                if not copy.exists():
                    copy.write_bytes(orig.read_bytes())
                    _shrink_thumb(copy, px)
                entry[f"img{px}"] = str(copy.relative_to(ORIGINALS))
            photos.append(entry)
    finally:
        await client.disconnect()
    return photos


def fetch_originals(model):
    with _lock:
        return asyncio.run(_fetch_originals_async(model))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "login":
        from app.telegram.client import login
        asyncio.run(login())
    elif len(sys.argv) > 1 and sys.argv[1] == "check":
        res = check_access()
        ok = sum(1 for s in res["channels"].values() if s["ok"])
        print(f"قنوات يمكن الوصول لها في فولدراتها: {ok}/88")
        for cid, s in res["channels"].items():
            if not s["ok"]:
                print(cid, s["note"])
    else:
        print("الأوامر: login | check")
