"""قسم الرفع على الموقع: موديل معتمد فقط، بسعر الموقع اللي كتبه هو.

المسار المثبت من فحص الكتالوج: دخول مدير وتحقق صلاحية، حل القسم
والفرعي بالاسم من الموقع نفسه، معرف حتمي من مفتاح الاختيار فإعادة
المحاولة تكمل في مكانها ولا تنشئ نسخة ثانية، الصور الأصلية أولًا،
المنتج مخفي، الألوان ثم المقاسات، تحقق بقراءة كاملة، والإظهار آخر
كتابة ثم تأكد أن الزائر يراه. الوصف فارغ دائمًا: كابشن التاجر وسعره
لا يخرجان من الهاتف أبدًا. بيانات المدير من إعدادات الهاتف فقط.
"""
import io
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid

from app.config import COLOUR_HEX, ORIGINALS
from app.services import catalog, selection

SITE_URL = "https://el-ammar-store.pages.dev"
FOLDER_PARENT = {"احذية": "أحذية حريمي", "شنط": "شنطة", "دهب": "دهب صيني"}
# أسماء أقسام المراجعة كما على الموقع؛ اسورة القديمة تُقبل وتُحوَّل
SUB_ALIAS = {"اسورة": "إسورة", "كروس": "شنط كروس",
             "شنطة كبيرة": "شنط هاند", "ميني": "شنط كروس"}
NS = uuid.UUID("6f1d2c3b-4a5e-4f60-8a7b-9c0d1e2f3a4b")


class UploadError(Exception):
    pass


def _http(method, url, body=None, headers=None, timeout=60):
    data = body
    hdrs = {"User-Agent": "shoozy-program", **(headers or {})}
    if isinstance(body, (dict, list)):
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return resp.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read() if e.fp else b""
        raise UploadError(
            f"الموقع رد {e.code}: {raw.decode('utf-8', 'replace')[:300]}")


def _json(method, url, body=None, headers=None):
    _, raw = _http(method, url, body, headers)
    return json.loads(raw.decode("utf-8")) if raw.strip() else None


class Site:
    """اتصال الموقع: اكتشاف عنوان القاعدة ومفتاح القراءة من صفحة
    الموقع نفسها، ودخول المدير ببيانات إعدادات الهاتف."""

    def __init__(self, settings, http=_http):
        self.settings = settings
        self.http = http
        self.base = None
        self.anon = None
        self.token = None

    def _call(self, method, url, body=None, headers=None):
        try:
            return self.http(method, url, body, headers)
        except UploadError:
            raise
        except Exception as e:
            raise UploadError(f"تعذر الوصول للموقع: {e}")

    def _j(self, method, url, body=None, headers=None):
        _, raw = self._call(method, url, body, headers)
        return json.loads(raw.decode("utf-8")) if raw.strip() else None

    def discover(self):
        if self.base:
            return
        _, raw = self._call("GET", SITE_URL + "/")
        blob = raw.decode("utf-8", "replace")
        for asset in re.findall(r'(?:src|href)="([^"]+\.js)"', blob):
            url = asset if asset.startswith("http") else \
                SITE_URL + "/" + asset.lstrip("/")
            _, raw = self._call("GET", url)
            blob += raw.decode("utf-8", "replace")
        bases = re.findall(r"https://[a-z0-9]+\.supabase\.co", blob)
        keys = re.findall(r"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\."
                          r"[A-Za-z0-9_\-]+", blob)
        if not bases or not keys:
            raise UploadError("ما لقيناش عنوان قاعدة الموقع في صفحته")
        self.base, self.anon = bases[0], keys[0]

    def _headers(self, admin=True):
        return {"apikey": self.anon,
                "Authorization": "Bearer " + (self.token if admin
                                              else self.anon)}

    def sign_in(self):
        self.discover()
        email = (self.settings.get("site_admin_email") or "").strip()
        password = self.settings.get("site_admin_password") or ""
        if not email or not password:
            raise UploadError(
                "بيانات مدير الموقع ناقصة — حطها في المزيد ← بيانات الموقع")
        data = self._j("POST",
                       self.base + "/auth/v1/token?grant_type=password",
                       {"email": email, "password": password},
                       {"apikey": self.anon})
        self.token = (data or {}).get("access_token")
        if not self.token:
            raise UploadError("دخول مدير الموقع ما نجحش")
        ok = self._j("POST", self.base + "/rest/v1/rpc/is_current_user_admin",
                     {}, self._headers())
        if ok is not True:
            raise UploadError("الحساب ده مش مدير الموقع")

    def rest(self, method, path, body=None, admin=True, extra=None):
        self.discover()
        headers = {**self._headers(admin), **(extra or {})}
        return self._j(method, self.base + "/rest/v1/" + path, body, headers)

    def upload_file(self, path, blob, content_type="image/jpeg"):
        self.discover()
        self._call("POST",
                   self.base + "/storage/v1/object/images/" + path,
                   blob, {**self._headers(), "Content-Type": content_type,
                          "x-upsert": "true"})
        return (self.base + "/storage/v1/object/public/images/" + path)


def _thumb_bytes(orig_path, fallback_path):
    """مصغرة 400 من الأصلية إن أمكن، وإلا نسخة التحليل المرتبطة بها."""
    try:
        from PIL import Image
        with Image.open(orig_path) as img:
            img = img.convert("RGB")
            img.thumbnail((400, 400))
            buf = io.BytesIO()
            img.save(buf, "JPEG", quality=72)
            return buf.getvalue()
    except Exception:
        return fallback_path.read_bytes()


def plan(item, price):
    """خطة رفع موديل معتمد، أو خطأ واضح قبل أي كتابة على الموقع."""
    if not item.get("approved"):
        raise UploadError("الموديل لسه مش معتمد — اعتمده من المراجعة الأول")
    probs = selection.problems(item)
    if probs:
        raise UploadError("؛ ".join(probs))
    try:
        price = int(str(price).strip())
    except (TypeError, ValueError):
        raise UploadError("سعر الموقع ناقص — اكتبه قبل الرفع")
    if price <= 0:
        raise UploadError("سعر الموقع لازم يكون أكبر من صفر")
    if item["folder"] == "احذية" and not item.get("sizes"):
        raise UploadError("مقاسات الحذاء ناقصة — حددها في المراجعة")
    selected = [p for p in item["photos"] if p.get("state") == "selected"]
    colours = []
    for p in selected:
        orig = ORIGINALS / p["orig"]
        if not orig.is_file() or orig.stat().st_size == 0:
            raise UploadError(f"الصورة الأصلية رقم {p['i']} مش موجودة")
        name = "" if item["folder"] == "دهب" else (p.get("colour") or "")
        colours.append({"name": name, "hex": COLOUR_HEX.get(name),
                        "photo": p, "orig": orig})
    pid = str(uuid.uuid5(NS, "product:" + item["key"]))
    return {"id": pid, "name": item["name"].strip(),
            "code": (item.get("code") or None) if item["folder"] != "دهب"
                    else None,
            "price": price, "folder": item["folder"],
            "category": SUB_ALIAS.get(item["category"], item["category"]),
            # الشنط والدهب بلا مقاسات: لا صف مقاس فارغ أصلًا
            "sizes": [str(s) for s in item.get("sizes") or []]
                     if item["folder"] == "احذية" else [],
            "colours": colours,
            "link": f"{SITE_URL}/#/p/{pid}"}


def _resolve_categories(site, plan_):
    cats = site.rest("GET", "categories?select=id,name,parent_id",
                     admin=False)
    parent = next((c for c in cats
                   if c["name"] == FOLDER_PARENT[plan_["folder"]]
                   and not c.get("parent_id")), None)
    if parent is None:
        raise UploadError(f"قسم «{FOLDER_PARENT[plan_['folder']]}» "
                          "مش موجود على الموقع")
    sub = next((c for c in cats if c["name"] == plan_["category"]
                and c.get("parent_id") == parent["id"]), None)
    if sub is None:
        raise UploadError(f"القسم الفرعي «{plan_['category']}» مش موجود "
                          "على الموقع — غيّره في المراجعة")
    return parent["id"], sub["id"]


def _check_duplicate(site, plan_):
    """نفس المعرف ظاهر ومطابق = اترفع قبل كده؛ كود عند منتج تاني = وقف."""
    rows = site.rest("GET", f"products?id=eq.{plan_['id']}&select=*")
    existing = rows[0] if rows else None
    if existing and existing.get("visible"):
        if (existing.get("name") == plan_["name"]
                and float(existing.get("price") or 0) == plan_["price"]):
            return existing
        raise UploadError("الموديل ده ظاهر على الموقع ببيانات مختلفة — "
                          "ما لمسناهوش: " + plan_["link"])
    if plan_["code"]:
        q = urllib.parse.quote(plan_["code"], safe="")
        rows = site.rest("GET", f"products?code=eq.{q}&select=id,name")
        others = [r for r in rows or [] if r["id"] != plan_["id"]]
        if others:
            raise UploadError(
                f"الكود {plan_['code']} موجود على الموقع في منتج تاني "
                f"«{others[0].get('name') or ''}» — ما رفعناش نسخة تانية: "
                f"{SITE_URL}/#/p/{others[0]['id']}")
    return existing


def _verify(site, plan_, category_id, subcategory_id, admin=True):
    rows = site.rest("GET", f"products?id=eq.{plan_['id']}&select=*",
                     admin=admin)
    if not rows:
        raise UploadError("المنتج ما ظهرش في قراءة التحقق")
    p = rows[0]
    checks = [(p.get("name"), plan_["name"], "الاسم"),
              (float(p.get("price") or 0), float(plan_["price"]), "السعر"),
              (p.get("category_id"), category_id, "القسم"),
              (p.get("subcategory_id"), subcategory_id, "القسم الفرعي"),
              (p.get("code"), plan_["code"], "الكود"),
              (p.get("description") or "", "", "الوصف")]
    for got, want, label in checks:
        if got != want:
            raise UploadError(f"التحقق وقع في {label}: على الموقع «{got}» "
                              f"والمطلوب «{want}» — المنتج لسه مخفي")
    colours = site.rest(
        "GET", f"product_colors?product_id=eq.{plan_['id']}"
               "&select=*&order=sort", admin=admin) or []
    if len(colours) != len(plan_["colours"]):
        raise UploadError("التحقق وقع في عدد الألوان — المنتج لسه مخفي")
    for row, want in zip(colours, plan_["colours"]):
        if (row.get("name") or "") != want["name"] or not row.get("images"):
            raise UploadError("التحقق وقع في لون أو صورته — المنتج لسه مخفي")
        sizes = site.rest(
            "GET", f"product_sizes?color_id=eq.{row['id']}&select=*",
            admin=admin) or []
        got = sorted(str(s.get("size") or "") for s in sizes)
        if got != sorted(plan_["sizes"]):
            raise UploadError("التحقق وقع في المقاسات — المنتج لسه مخفي")
    return p


def upload_item(key, site=None):
    """يرفع موديلًا معتمدًا واحدًا ويتحقق ويظهره، أو يسيبه مخفيًا بالسبب."""
    item = next((x for x in selection.items() if x["key"] == key), None)
    if item is None:
        raise UploadError("موديل غير مختار")
    if item.get("uploaded_link"):
        return item["uploaded_link"]
    plan_ = plan(item, catalog.site_prices().get(key))
    site = site or Site(catalog.settings())
    site.sign_in()
    category_id, subcategory_id = _resolve_categories(site, plan_)
    existing = _check_duplicate(site, plan_)
    if existing and existing.get("visible"):
        selection.mark_uploaded(key, plan_["link"])
        return plan_["link"]
    # الصور أولًا: ملف يتيم أهون من منتج بلا صور
    colour_rows, size_rows = [], []
    for ci, colour in enumerate(plan_["colours"], 1):
        photo = colour["photo"]
        stem = f"products/{plan_['id']}-{ci}-1"
        full = site.upload_file(stem + "-full.jpg",
                                colour["orig"].read_bytes())
        thumb = site.upload_file(
            stem + "-thumb.jpg",
            _thumb_bytes(colour["orig"], ORIGINALS / photo["img800"]))
        cid = str(uuid.uuid5(NS, f"colour:{plan_['id']}:{ci}"))
        colour_rows.append({
            "id": cid, "product_id": plan_["id"], "name": colour["name"],
            "hex": colour["hex"], "sort": ci,
            "images": [{"full": full, "thumb": thumb,
                        "focus_x": 50, "focus_y": 65}]})
        for size in plan_["sizes"]:
            size_rows.append({
                "id": str(uuid.uuid5(NS, f"size:{cid}:{size}")),
                "color_id": cid, "size": size, "status": "available"})
    product = {"id": plan_["id"], "name": plan_["name"],
               "description": "", "price": plan_["price"],
               "old_price": None, "code": plan_["code"],
               "category_id": category_id,
               "subcategory_id": subcategory_id,
               "visible": False, "featured": False}
    merge = {"Prefer": "resolution=merge-duplicates,return=minimal"}
    site.rest("POST", "products", product, extra=merge)
    site.rest("POST", "product_colors", colour_rows, extra=merge)
    if size_rows:
        site.rest("POST", "product_sizes", size_rows, extra=merge)
    _verify(site, plan_, category_id, subcategory_id)
    site.rest("PATCH", f"products?id=eq.{plan_['id']}",
              {"visible": True}, extra={"Prefer": "return=minimal"})
    _verify(site, plan_, category_id, subcategory_id, admin=False)
    selection.mark_uploaded(key, plan_["link"])
    return plan_["link"]


def start_upload(key, site=None):
    """ضغط رفع: الموديل يختفي من المراجعة فورًا ويظهر في حالة الرفع
    بيترفع، والرفع نفسه يكمل في الخلفية وحالته تتحدث هناك."""
    import threading
    item = next((x for x in selection.items() if x["key"] == key), None)
    if item is None:
        raise UploadError("موديل غير مختار")
    if item.get("upload_state") in ("uploading", "uploaded"):
        return item.get("upload_state")
    # بوابات قبل ما يختفي: معتمد وسعر ومقاسات حذاء وصور أصلية
    plan(item, catalog.site_prices().get(key))
    selection.mark_uploading(key)

    def run():
        try:
            upload_item(key, site=site)
        except Exception as e:
            selection.mark_upload_failed(key, e)

    threading.Thread(target=run, daemon=True).start()
    return "uploading"


def upload_approved(site=None):
    """يرفع كل المعتمد اللي لسه ما اترفعش، واحد واحد، ويرجع النتائج."""
    results = []
    for item in selection.items():
        if item.get("approved") and not item.get("uploaded_link"):
            try:
                results.append((item["key"], upload_item(item["key"], site),
                                ""))
            except UploadError as e:
                results.append((item["key"], "", str(e)))
    return results
