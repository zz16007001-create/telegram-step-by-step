"""خادم الواجهة على الهاتف فقط (127.0.0.1) — توجيه الطلبات للخدمات.

كل نص تاجر/اسم قناة يُهرَّب في العرض، وكل POST محمي برمز حماية،
والجلسة ثابتة في data/ حتى بعد تحديث البرنامج.
"""
import json
import secrets
import threading
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

from app.config import DATA, ORIGINALS, PORT, VERSION
from app.rules import user_rules
from app.rules.engine import load_rules
from app.ai import providers
from app.services import (autostart, catalog, claude_gate,
                          selection, self_update, upload)
from app.web import views
from app.web.cat_icons import ICONS as CAT_ICONS
from app.web.auth import COOKIE, COOKIE_MAX_AGE, LoginState


def _safe_back(back):
    back = back or "/"
    if not back.startswith("/") or back.startswith("//"):
        return "/"
    # ترويسة التحويل لا تقبل عربيًا (folder=الكل مثلًا): رمّز الرابط
    # قبل الإرسال، وإلا وقع الاتصال وظهرت صفحة خطأ في المتصفح.
    return quote(back, safe="/?=&%")


def _page_params(q):
    """دفعة كروت صغيرة وبدايتها — التحميل على دفعات مع التمرير."""
    try:
        limit = max(12, min(48, int((q.get("limit") or ["24"])[0])))
    except ValueError:
        limit = 24
    try:
        offset = max(0, int((q.get("offset") or ["0"])[0]))
    except ValueError:
        offset = 0
    return limit, offset


def make_handler(login_state, job=None,
                 update_check=None, update_apply=None):
    job = job or catalog.JOB
    update_check = update_check or self_update.check
    update_apply = update_apply or self_update.apply_update

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, body, code=200, ctype="text/html; charset=utf-8", extra=None):
            # رد واحد فقط لكل طلب: أي محاولة إرسال ثانية (خطأ بعد إرسال
            # ناجح مثلًا) تُتجاهل، فلا تصل ترويسات مكررة للمتصفح أبدًا.
            if getattr(self, "_sent", False):
                return
            self._sent = True
            data = body if isinstance(body, bytes) else body.encode("utf-8")
            self.close_connection = True
            try:
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Connection", "close")
                self.send_header("Content-Security-Policy",
                                 "default-src 'none'; style-src 'unsafe-inline'; "
                                 "script-src 'unsafe-inline'; img-src 'self'; "
                                 "connect-src 'self'; form-action 'self'")
                self.send_header("X-Content-Type-Options", "nosniff")
                for k, v in (extra or {}).items():
                    if k.lower() != "content-length":
                        self.send_header(k, v)
                self.end_headers()
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def _is_ajax(self):
            return self.headers.get("X-Ajax") == "1"

        def _redirect(self, back, extra=None):
            if self._is_ajax():
                return self._send(json.dumps(
                    {"ok": True, "redirect": _safe_back(back), **(extra or {})},
                    ensure_ascii=False),
                    ctype="application/json; charset=utf-8")
            self._send("", 303, extra={"Location": _safe_back(back)})

        def _cookie(self):
            for part in (self.headers.get("Cookie") or "").split(";"):
                if "=" in part:
                    k, v = part.strip().split("=", 1)
                    if k == COOKIE:
                        return v
            return None

        def _authed(self):
            return login_state.cookie_valid(self._cookie())

        def _error(self, message, code=400):
            if self._is_ajax():
                return self._send(json.dumps(
                    {"ok": False, "error": message}, ensure_ascii=False),
                    code, ctype="application/json; charset=utf-8")
            self._send(views.page("خطأ", f"<p class=\"bad\">{views.esc(message)}</p>"
                                         "<p><a href=\"/\">← digest</a></p>"), code)

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/healthz":
                # فحص جاهزية للزرار اليدوي والمشرف: بلا بيانات حساسة.
                return self._send(json.dumps(
                    {"ok": True, "app": "shoozy", "version": VERSION}),
                    ctype="application/json; charset=utf-8")
            q = parse_qs(u.query)
            if u.path == "/login":
                cookie = login_state.try_login((q.get("code") or [""])[0])
                if not cookie:
                    return self._error("رابط الدخول غير صالح — افتحه من اختصار البرنامج", 403)
                return self._send(views.page("دخول", "<p>تم الدخول. <a href=\"/\">افتح digest</a></p>"),
                                  extra={"Set-Cookie": f"{COOKIE}={cookie}; Path=/; HttpOnly; "
                                                       f"SameSite=Lax; Max-Age={COOKIE_MAX_AGE}"})
            if not self._authed():
                return self._error("افتح البرنامج من اختصاره على الهاتف مرة واحدة، "
                                   "وبعدها الجلسة ثابتة حتى بعد التحديث", 403)
            try:
                csrf = login_state.csrf_token()
                if u.path == "/":
                    folder = (q.get("folder") or ["احذية"])[0]
                    if folder not in ("احذية", "شنط", "دهب"):
                        folder = "احذية"
                    # digest دفعات بمواعيدها: فتحها يجهز المستحقة
                    # ويبدأ جلبها، والمعاينة لا تدخل فيها أبدًا
                    catalog.ensure_digest(job=job)
                    models = catalog.apply_merges(catalog.digest_models(
                        folder=folder))
                    chosen = selection.selected_keys()
                    for m in models:
                        m["selected"] = m["key"] in chosen
                    progress = {**job.progress,
                                "last_update":
                                    catalog.digest_last_updated_at(),
                                "last_result": catalog.update_status()}
                    limit, offset = _page_params(q)
                    return self._send(views.render_digest(
                        models, folder, catalog.site_prices(), csrf,
                        progress, batch=catalog.current_digest_batch(),
                        queue=catalog.digest_queue_count(),
                        next_at=catalog.digest_boundaries()[2].isoformat(),
                        limit=limit, offset=offset,
                        fragment=bool(q.get("fragment"))))
                if u.path == "/preview":
                    _, channels = load_rules()
                    saved = catalog.preview_filter()
                    today = datetime.now(catalog.CAIRO).date()
                    if q.get("refresh_days"):
                        refresh_days = catalog.save_settings(
                            {"refresh_days": q["refresh_days"][0]}
                        )["refresh_days"]
                    else:
                        refresh_days = catalog.settings()["refresh_days"]
                    default_from = (today - timedelta(
                        days=refresh_days - 1)).isoformat()

                    def valid_ids(values):
                        return [int(v) for v in values or []
                                if v.isdigit() and int(v) in channels]

                    display_ids = valid_ids(q.get("display_channel"))
                    legacy_ids = valid_ids(q.get("channel"))
                    update_ids = valid_ids(q.get("update_channel"))
                    if "applied" in q or "folder" in q or display_ids \
                            or legacy_ids:
                        folder = (q.get("folder_btn") or q.get("folder")
                                  or [saved.get("folder") or "احذية"])[0]
                        if folder not in ("احذية", "شنط", "دهب"):
                            folder = "احذية"
                        chosen_ids = display_ids or legacy_ids
                        if chosen_ids and "folder" not in q \
                                and "folder_btn" not in q:
                            folder = channels[chosen_ids[0]].folder
                        date_from = (q.get("from") or
                                     [saved.get("from") or default_from])[0]
                        date_to = (q.get("to") or
                                   [saved.get("to") or today.isoformat()])[0]
                        display_ids = list(dict.fromkeys(chosen_ids))
                        if not update_ids:
                            update_ids = [int(i) for i in
                                          saved.get("update_channels")
                                          or [] if str(i).isdigit()
                                          and int(i) in channels]
                        catalog.save_preview_filter(
                            folder, date_from, date_to, display_ids,
                            update_channel_ids=update_ids)
                    else:
                        folder = saved.get("folder") or "احذية"
                        if folder not in ("احذية", "شنط", "دهب"):
                            folder = "احذية"
                        date_from = saved.get("from") or default_from
                        date_to = saved.get("to") or today.isoformat()
                        display_ids = [int(i) for i in
                                       saved.get("channels") or []
                                       if str(i).isdigit()
                                       and int(i) in channels]
                        update_ids = [int(i) for i in
                                      saved.get("update_channels") or []
                                      if str(i).isdigit()
                                      and int(i) in channels]
                    try:
                        start_day = datetime.strptime(
                            date_from, "%Y-%m-%d").date()
                        end_day = datetime.strptime(
                            date_to, "%Y-%m-%d").date()
                    except ValueError:
                        start_day = today - timedelta(days=refresh_days - 1)
                        end_day = today
                        date_from, date_to = (start_day.isoformat(),
                                              end_day.isoformat())
                    if start_day > end_day:
                        start_day, end_day = end_day, start_day
                        date_from, date_to = (start_day.isoformat(),
                                              end_day.isoformat())
                    # المعروض بوستات القنوات المحددة في كارت فلترة بس،
                    # وفي قسمها المختار ومدتها المختارة.
                    selected = [channels[i] for i in display_ids
                                if channels[i].folder == folder]
                    chosen = selection.selected_keys()
                    merges_list = catalog.merges()
                    raw_by_channel = catalog.cached_models_by_channel(
                        [c.id for c in selected])
                    by_channel = {}
                    for channel in selected:
                        models = catalog.filter_models_by_date(
                            catalog.apply_merges(
                                raw_by_channel.get(channel.id, []),
                                merges_list),
                            date_from, date_to)
                        for m in models:
                            m["selected"] = m["key"] in chosen
                        by_channel[channel.id] = models
                    progress = {**job.progress,
                                "last_update": catalog.last_updated_at(),
                                "last_result": catalog.update_status()}
                    limit, offset = _page_params(q)
                    return self._send(views.render_preview(
                        channels, selected, by_channel,
                        catalog.site_prices(), csrf, progress,
                        days=refresh_days,
                        folder=folder, date_from=date_from,
                        date_to=date_to, saved_ids=update_ids,
                        display_ids=display_ids, limit=limit, offset=offset,
                        fragment=bool(q.get("fragment")),
                        updated_map=catalog.channel_updated_at()))
                if u.path == "/upload-status":
                    return self._send(views.render_upload_status(
                        selection.upload_items(), catalog.site_prices(),
                        csrf))
                if u.path == "/api/upload-state":
                    state = [{k: x.get(k) for k in
                              ("key", "upload_state", "upload_error",
                               "uploaded_link")}
                             for x in selection.upload_items()]
                    return self._send(json.dumps(state, ensure_ascii=False),
                                      ctype="application/json; charset=utf-8")
                if u.path == "/more":
                    _, channels = load_rules()
                    return self._send(views.render_more(
                        catalog.settings(), user_rules.list_rules(), channels, csrf,
                        ignored_texts=catalog.ignored_texts(), gate=claude_gate.state(),
                        autostart=autostart.autostart_status()))
                if u.path == "/add-rule":
                    _, channels = load_rules()
                    cid = int((q.get("channel") or ["0"])[0])
                    msg = (q.get("msg") or [""])[0]
                    back = _safe_back((q.get("back") or ["/"])[0])
                    channel = channels.get(cid)
                    if channel is None:
                        return self._error("قناة غير معروفة", 404)
                    caption = ""
                    for model in catalog.cached_models(channel_id=cid):
                        if str(model.get("msg_id")) == msg:
                            caption = model.get("caption") or ""
                            break
                    return self._send(views.render_add_rule(
                        channel, caption, csrf, back, msg))
                if u.path == "/review":
                    selection.WORKER.wake()
                    return self._send(views.render_review(
                        selection.review_items(), catalog.site_prices(), csrf,
                        selection.custom_colours(), selection.problems))
                if u.path == "/api/review-state":
                    state = [{k: x.get(k) for k in
                              ("key", "light", "strong", "photos_ready",
                               "name", "category", "approved",
                               "light_error", "strong_error", "error")}
                             for x in selection.items()]
                    return self._send(json.dumps(state, ensure_ascii=False),
                                      ctype="application/json; charset=utf-8")
                if u.path.startswith("/orig/"):
                    rel = u.path[len("/orig/"):]
                    from urllib.parse import unquote
                    path = (ORIGINALS / unquote(rel)).resolve()
                    if (str(path).startswith(str(ORIGINALS.resolve()))
                            and path.suffix == ".jpg" and path.is_file()):
                        return self._send(
                            path.read_bytes(), ctype="image/jpeg",
                            extra={"Cache-Control":
                                   "private, max-age=86400, immutable"})
                    return self._send("غير موجود", 404, "text/plain; charset=utf-8")
                if u.path.startswith("/cat/"):
                    import base64 as _b64
                    name = Path(u.path).name
                    if name in CAT_ICONS:
                        return self._send(
                            _b64.b64decode(CAT_ICONS[name]),
                            ctype="image/jpeg" if name.endswith(".jpg")
                            else "image/png",
                            extra={"Cache-Control":
                                   "private, max-age=604800, immutable"})
                    return self._send("غير موجود", 404, "text/plain; charset=utf-8")
                if u.path == "/api/progress":
                    progress = {**job.progress,
                                "last_result": catalog.update_status()}
                    return self._send(json.dumps(progress, ensure_ascii=False),
                                      ctype="application/json; charset=utf-8")
                if u.path.startswith("/thumb/"):
                    name = Path(u.path).name
                    path = DATA / "thumbs" / name
                    if name.endswith(".jpg") and path.is_file():
                        return self._send(
                            path.read_bytes(), ctype="image/jpeg",
                            extra={"Cache-Control":
                                   "private, max-age=86400, immutable"})
                    return self._send("غير موجود", 404, "text/plain; charset=utf-8")
                return self._error("صفحة غير موجودة", 404)
            except Exception as e:
                return self._error(str(e), 500)

        def _form(self):
            """قراءة جسم النموذج بصيغتيه: العادية وmultipart.

            المتصفح لو بعت FormData خام توصل multipart، وقراءتها
            بـ parse_qs وحدها تضيّع كل الخانات فيُرفض الطلب كله.
            """
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length)
            ctype = self.headers.get("Content-Type") or ""
            if "multipart/form-data" not in ctype:
                return parse_qs(raw.decode("utf-8", "replace"))
            boundary = ctype.partition("boundary=")[2].strip().strip('"')
            form = {}
            if not boundary:
                return form
            for part in raw.split(("--" + boundary).encode()):
                head, _, body = part.partition(b"\r\n\r\n")
                if b'name="' not in head:
                    continue
                name = head.split(b'name="', 1)[1].split(b'"', 1)[0]
                value = body[:-2] if body.endswith(b"\r\n") else body
                form.setdefault(name.decode("utf-8", "replace"), []).append(
                    value.decode("utf-8", "replace"))
            return form

        def do_POST(self):
            u = urlparse(self.path)
            if not self._authed():
                return self._error("غير مسجل — افتح البرنامج من اختصاره", 403)
            form = self._form()
            if not secrets.compare_digest((form.get("token") or [""])[0],
                                          login_state.csrf_token()):
                return self._error("رمز حماية غير صالح — حدّث الصفحة وحاول تاني", 403)
            back = _safe_back((form.get("back") or ["/"])[0])
            try:
                if u.path == "/refresh":
                    values = form.get("channels") or form.get("channel") or []
                    _, channels = load_rules()
                    scope = (form.get("scope") or [""])[0]
                    folder = (form.get("folder") or [""])[0]
                    if scope == "all" or values == ["all"]:
                        ids = list(channels)
                    elif scope == "folder":
                        ids = [c.id for c in channels.values()
                               if c.folder == folder]
                    else:
                        ids = [int(v) for v in values if v.isdigit()
                               and int(v) in channels]
                    # عدد أيام التحديث خانته المستقلة، لا يُشتق من
                    # تاريخ عرض فلترة ولا يتغير بتغييره أبدًا.
                    if form.get("refresh_days"):
                        days = catalog.save_settings(
                            {"refresh_days": form["refresh_days"][0]}
                        )["refresh_days"]
                    elif form.get("days"):
                        days = catalog.save_settings(
                            {"refresh_days": form["days"][0]}
                        )["refresh_days"]
                    else:
                        days = catalog.settings()["refresh_days"]
                    if folder in ("احذية", "شنط", "دهب"):
                        saved = catalog.preview_filter()
                        display_ids = [int(i) for i in
                                       saved.get("channels") or []
                                       if str(i).isdigit()
                                       and int(i) in channels]
                        if form.get("display_channel"):
                            display_ids = [int(v) for v in
                                           form["display_channel"]
                                           if v.isdigit()
                                           and int(v) in channels]
                        catalog.save_preview_filter(
                            folder,
                            (form.get("from") or [saved.get("from") or ""])[0],
                            (form.get("to") or [saved.get("to") or ""])[0],
                            display_ids, update_channel_ids=ids)
                    if ids:
                        job.start(ids, days)
                    return self._redirect(back if back != "/" else "/preview")
                if u.path == "/api/progress-ack":
                    job.acknowledge()
                    return self._send(json.dumps(job.progress, ensure_ascii=False),
                                      ctype="application/json; charset=utf-8")
                if u.path == "/refresh-stop":
                    job.stop()
                    return self._redirect(back if back != "/" else "/preview")
                if u.path == "/models-action":
                    action = (form.get("action") or [""])[0]
                    if action == "merge":
                        price = (form.get("merge_price") or [""])[0].strip() or None
                        catalog.merge_models(form.get("pick") or [], price)
                    elif action == "finish":
                        catalog.save_site_prices(
                            {k[6:]: v[0] for k, v in form.items()
                             if k.startswith("price_")})
                        current = catalog.current_digest_batch()
                        catalog.clear_digest()
                        if (current and job.progress.get("kind") == "digest"
                                and job.progress.get("batch_id")
                                == current["id"]):
                            job.stop()  # خلصت أثناء جلبها: وقف جلبها
                        selection.WORKER.wake()
                        return self._redirect("/review")
                    elif action == "prices":
                        catalog.save_site_prices(
                            {k[6:]: v[0] for k, v in form.items()
                             if k.startswith("price_")})
                    return self._redirect(back)
                if u.path == "/select-toggle":
                    catalog.save_site_prices(
                        {k[6:]: v[0] for k, v in form.items()
                         if k.startswith("price_")})
                    model = catalog.model_by_key(
                        (form.get("select_key") or [""])[0])
                    if model is None:
                        return self._error("موديل غير موجود", 404)
                    chosen = selection.toggle(model)
                    return self._redirect(back, {"selected": chosen})
                if u.path == "/review-photo":
                    key = (form.get("key") or [""])[0]
                    if form.get("exclude"):
                        selection.set_photo(
                            key, int(form["exclude"][0]), state="excluded")
                    elif form.get("colour"):
                        i, _, colour = form["colour"][0].partition("|")
                        if colour == "__custom__":
                            colour = (form.get("custom_colour") or [""])[0].strip()
                        if colour:
                            selection.set_photo(key, int(i), colour=colour)
                    return self._redirect("/review")
                if u.path == "/review-retry":
                    selection.retry_failed(
                        (form.get("key") or [None])[0] or None)
                    return self._redirect("/review")
                if u.path == "/review-undo":
                    selection.undo_exclude((form.get("key") or [""])[0])
                    return self._redirect("/review")
                if u.path == "/review-data":
                    key = (form.get("key") or [""])[0]
                    if form.get("category"):
                        selection.edit_data(key, category=form["category"][0])
                    else:
                        sizes = [int(v) for v in form.get("size") or []]
                        if not sizes:
                            text = (form.get("sizes_text") or [""])[0]
                            sizes = [t.strip() for t in
                                     text.replace("،", ",").split(",") if t.strip()]
                        selection.edit_data(
                            key, name=(form.get("name") or [""])[0].strip(),
                            code=(form.get("code") or [""])[0].strip() or None,
                            sizes=sizes)
                        price = (form.get("site_price") or [""])[0]
                        catalog.save_site_prices({key: price})
                    return self._redirect("/review")
                if u.path == "/review-approve":
                    try:
                        selection.approve((form.get("key") or [""])[0])
                    except ValueError as e:
                        return self._error(str(e))
                    return self._redirect("/review")
                if u.path == "/review-remove":
                    key = (form.get("key") or [""])[0]
                    selection.remove(key)
                    catalog.save_site_prices({key: ""})
                    return self._redirect("/review")
                if u.path == "/review-upload":
                    try:
                        upload.start_upload((form.get("key") or [""])[0])
                    except upload.UploadError as e:
                        return self._error(str(e))
                    return self._redirect("/upload-status")
                if u.path == "/unmerge":
                    catalog.unmerge((form.get("merge_id") or [""])[0])
                    return self._redirect(back)
                if u.path == "/ignore-text":
                    model = catalog.model_by_key(
                        (form.get("ignore_key") or [""])[0])
                    if model is None:
                        return self._error("موديل غير موجود", 404)
                    catalog.ignore_model_text(model)
                    return self._redirect(back)
                if u.path == "/unignore-text":
                    catalog.unignore_text((form.get("entry_id") or [""])[0])
                    return self._redirect("/more")
                if u.path == "/add-rule":
                    _, channels = load_rules()
                    cid = int((form.get("channel") or ["0"])[0])
                    msg = (form.get("msg") or [""])[0]
                    channel = channels[cid]
                    caption = ""
                    for model in catalog.cached_models(channel_id=cid):
                        if str(model.get("msg_id")) == msg:
                            caption = model.get("caption") or ""
                            break
                    shapes = {f: (form.get(f) or [""])[0]
                              for f in ("price", "code", "sizes")}
                    rules, result = user_rules.try_rules(channel, caption, shapes)
                    if (form.get("action") or [""])[0] == "save":
                        user_rules.save_rules(rules)
                        return self._redirect(back)
                    return self._send(views.render_add_rule(
                        channel, caption, login_state.csrf_token(), back, msg,
                        result=result, shapes=shapes))
                if u.path == "/delete-rule":
                    user_rules.delete_rule((form.get("rule_id") or [""])[0])
                    return self._redirect("/more")
                if u.path == "/claude-gate":
                    action = (form.get("action") or [""])[0]
                    password = (form.get("password") or [""])[0]
                    confirm = (form.get("confirm") or [""])[0]
                    msg, code = "", ""
                    try:
                        if action == "setup":
                            code = claude_gate.setup(password, confirm)
                            msg = "اتعملت كلمة السر. احفظ كود الاستعادة اللي تحت."
                        elif action == "connect":
                            claude_gate.connect(password)
                            msg = "تم الاتصال بـ Muse."
                        elif action == "disconnect":
                            claude_gate.disconnect()
                            msg = "اتقفل الاتصال بـ Muse."
                        elif action == "forgot":
                            code = claude_gate.reset_with_recovery(
                                (form.get("recovery_code") or [""])[0],
                                password, confirm)
                            msg = ("اتعملت كلمة سر جديدة والاتصال مقفول. "
                                   "احفظ كود الاستعادة الجديد اللي تحت.")
                        else:
                            raise ValueError("إجراء غير معروف")
                    except ValueError as e:
                        msg = str(e)
                    _, channels = load_rules()
                    return self._send(views.render_more(
                        catalog.settings(), user_rules.list_rules(), channels,
                        login_state.csrf_token(),
                        ignored_texts=catalog.ignored_texts(),
                        gate=claude_gate.state(), gate_msg=msg,
                        recovery_code=code))
                if u.path in ("/settings", "/ai-test"):
                    catalog.save_settings({
                        **({"refresh_days": form["refresh_days"][0]}
                           if form.get("refresh_days") else {}),
                        **{f: (form.get(f) or [""])[0] for f in
                           ("gemini_key", "light_model", "strong_model",
                            "backup_key", "backup_model",
                            "cf_account_id", "cf_token", "cf_model",
                            "site_admin_email",
                            "site_admin_password")}})
                    if u.path == "/settings":
                        return self._redirect("/more")
                    _, channels = load_rules()
                    return self._send(views.render_more(
                        catalog.settings(), user_rules.list_rules(), channels,
                        login_state.csrf_token(),
                        ignored_texts=catalog.ignored_texts(), gate=claude_gate.state(),
                        ai_msg=providers.test_connection(catalog.settings())))
                if u.path in ("/update-check", "/update-apply"):
                    manifest, message = update_check()
                    _, channels = load_rules()
                    if manifest and u.path == "/update-apply":
                        version = update_apply(manifest)
                        self._send(views.page(
                            "تم التحديث",
                            f"<p>تم التحديث إلى {views.esc(version)}، البرنامج "
                            "بيعيد تشغيل نفسه وإعداداتك واتصالك محفوظة.</p>"))
                        threading.Timer(0.5, self_update.restart).start()
                        return
                    if manifest:
                        message = (f"فيه تحديث {manifest['version']} جاهز — "
                                   "دوس «حدّث دلوقتي»")
                    return self._send(views.render_more(
                        catalog.settings(), user_rules.list_rules(), channels,
                        login_state.csrf_token(), update_msg=message,
                        ignored_texts=catalog.ignored_texts(), gate=claude_gate.state(),
                        autostart=autostart.autostart_status()))
                return self._error("صفحة غير موجودة", 404)
            except Exception as e:
                return self._error(str(e), 400)

    return Handler


def serve(port=PORT):
    # حجز المنفذ أولًا: نسخة تانية بتفشل هنا قبل ما تلمس رابط الدخول
    # أو تشغّل مجدول دفعات تاني على نفس جلسة تيليجرام.
    holder = {}

    class _LazyLogin:
        def __getattr__(self, name):
            return getattr(holder["state"], name)

    server = ThreadingHTTPServer(("127.0.0.1", port),
                                 make_handler(_LazyLogin()))
    holder["state"] = LoginState(port=port)
    try:
        autostart.ensure_autostart()
    except Exception:
        pass  # التجهيز التلقائي ما يوقفش البرنامج أبدًا
    catalog.start_digest_scheduler()
    print(f"البرنامج يعمل على http://127.0.0.1:{port}", flush=True)
    print("رابط الدخول أول مرة (وبعده الجلسة ثابتة):",
          holder["state"].link, flush=True)
    server.serve_forever()
