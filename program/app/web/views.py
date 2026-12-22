"""عرض الواجهة: أبيض في لبني، كارتين موديلات جنب بعض.

الكارت بلا شرح بجانب الاستخراجات: سطور التاجر كما كُتبت، عدد الصور
على الصورة من تحت، الضغط على الصورة لبوست تيليجرام، زر الكابشن
الأصلي مخفي، خانة سعر الموقع، علامة اختيار للضم، وزر أضف قاعدة
للموديل المراجعة أو الناقص. الدهب سعر فقط بلا كود ولا مقاسات.
"""
import html
from urllib.parse import quote

from app.config import FOLDERS, VERSION
from app.rules.user_rules import FIELD_AR

STATUS_AR = {"accepted": "مقبول", "review": "مراجعة", "excluded": "مستبعد"}

CSS = """
*{box-sizing:border-box}body{font-family:system-ui,sans-serif;margin:0;background:#eef5fc;color:#0d2b45}
header{background:linear-gradient(135deg,#1565c0,#42a5f5);color:#fff;padding:14px 16px}
header h1{font-size:20px;margin:0}header p{margin:4px 0 0;font-size:13px;opacity:.92}
nav{display:flex;gap:8px;padding:10px 12px;background:#fff;border-bottom:1px solid #cfe3f5;flex-wrap:wrap}
nav a{color:#1565c0;font-weight:700;text-decoration:none;padding:6px 12px;border-radius:999px;background:#e3f0fb}
main{padding:8px;max-width:900px;margin:auto}h2{font-size:17px;margin:16px 0 8px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.card{background:#fff;border:1px solid #cfe3f5;border-radius:12px;padding:6px;overflow:hidden}
.photo{position:relative;display:block}.photo img{width:100%;aspect-ratio:4/5;object-fit:cover;border-radius:8px;background:#dcecf9;display:block}
.noimg{aspect-ratio:4/5;display:flex;align-items:center;justify-content:center;background:#dcecf9;border-radius:10px;color:#567}
.count{position:absolute;bottom:8px;inset-inline-start:8px;background:rgba(13,43,69,.82);color:#fff;
padding:2px 10px;border-radius:999px;font-size:13px;font-weight:700}
.badge{display:inline-block;padding:1px 8px;border-radius:999px;font-size:11px;font-weight:700}
.card-head{display:flex;justify-content:space-between;align-items:center;gap:6px;margin:6px 2px 2px}
.accepted{background:#e0f2e4;color:#146c2e}.review{background:#fff3cd;color:#8a6d00}.excluded{background:#f3d9d9;color:#8c1d1d}
.lines{display:flex;flex-wrap:wrap;gap:0 12px;justify-content:space-between;align-items:flex-start;font-size:14px;line-height:1.55;font-weight:600;word-break:break-word;margin:0 2px}
.price-lines{display:flex;flex-direction:column;align-items:flex-start}
.price-line{color:#c62828;font-weight:800}
.code-line{margin-inline-start:auto;text-align:left}
.size-line{margin-inline:auto}
.meta{font-size:12px;color:#567;line-height:1.5}
button,.btn{background:#1565c0;color:#fff;border:0;border-radius:10px;padding:9px 14px;font-size:14px;
font-weight:700;cursor:pointer;display:inline-block;text-decoration:none}
button.secondary,.btn.secondary{background:#e3f0fb;color:#1565c0}
button.danger{background:#c62828}input,select,textarea{font-size:15px;padding:8px;border:1px solid #b9d4ee;border-radius:8px;width:100%}
label{font-size:14px;font-weight:600;display:block;margin:10px 0 4px}
details{margin-top:4px}summary{cursor:pointer;color:#1565c0;font-weight:700;font-size:13px}
pre{white-space:pre-wrap;word-break:break-word;background:#f4f9fe;border:1px solid #dcecf9;border-radius:8px;
padding:10px;font-family:inherit;font-size:14px;line-height:1.7}
.chan{display:flex;justify-content:space-between;gap:10px;align-items:center;padding:10px 12px;background:#fff;
border:1px solid #cfe3f5;border-radius:10px;margin:6px 0}.chan label{margin:0;display:flex;gap:8px;align-items:center}
.chan input{width:auto}.ok{color:#146c2e}.bad{color:#8c1d1d}.small{font-size:13px;color:#567}
.bar{height:14px;background:#dcecf9;border-radius:999px;overflow:hidden;margin:8px 0}
.bar i{display:block;height:100%;background:#1565c0;width:0;transition:width .4s}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:10px 0}
.pick{display:flex;gap:4px;align-items:center;font-size:13px;font-weight:600;margin:0}.pick input{width:auto}
.card-foot{position:relative;margin-top:4px}.card-foot details{margin-top:0}
.card-foot .pick{position:absolute;left:0;top:1px}
.ignore-row{display:flex;margin-top:6px}
button.ignore-btn{margin-inline-start:auto;padding:4px 10px;font-size:12px;border-radius:8px}
.card-controls{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:6px}
.site-price{display:flex;gap:4px;align-items:center;flex:1;min-width:130px;font-size:13px;font-weight:600}.site-price input{flex:1;padding:6px;font-size:14px}
.thumbs{display:grid;grid-template-columns:1fr;gap:4px}.thumbs.multi{grid-template-columns:1fr 1fr}.thumbs img{width:100%}
"""

JS = """
let sawRunning=false;
async function pollProgress(){
  const box=document.getElementById('progress'); if(!box) return;
  try{
    const r=await fetch('/api/progress'); const p=await r.json();
    const pct=p.total?Math.round(p.done*100/p.total):0;
    box.querySelector('i').style.width=pct+'%';
    const states={idle:'لا تحديث شغال',running:'بيحدّث: '+p.current,stopped:'وقف التحديث',done:'انتهى التحديث'};
    box.querySelector('.ptext').textContent=(states[p.state]||p.state)+' — '+p.done+'/'+p.total+(p.errors.length?' — أخطاء: '+p.errors.length:'');
    if(p.state==='running'){ sawRunning=true; setTimeout(pollProgress,800); }
    else if(p.state==='done'||p.state==='stopped'){
      const reloadOnce=sawRunning; sawRunning=false;
      try{ await fetch('/api/progress-ack',{method:'POST',
        headers:{'Content-Type':'application/x-www-form-urlencoded'},
        body:new URLSearchParams({token:box.dataset.csrf||''})}); }catch(e){}
      if(reloadOnce) setTimeout(()=>location.reload(),600);
    }
  }catch(e){ setTimeout(pollProgress,1500); }
}
document.addEventListener('DOMContentLoaded',pollProgress);
"""


def esc(x):
    return html.escape(str(x if x is not None else ""), quote=True)


def page(title, body):
    return (f"<!DOCTYPE html><html lang=\"ar\" dir=\"rtl\"><head><meta charset=\"utf-8\">"
            f"<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<title>{esc(title)}</title><style>{CSS}</style></head><body>"
            f"<header><h1>شوزي — الموديلات</h1>"
            f"<p>الإصدار {esc(VERSION)} — أسعار التجار على هاتفك فقط ولا تُنشر</p></header>"
            f"<nav><a href=\"/\">الموديلات</a><a href=\"/preview\">المعاينة</a>"
            f"<a href=\"/channels\">القنوات والتحديث</a><a href=\"/more\">المزيد</a></nav>"
            f"<main>{body}</main><script>{JS}</script></body></html>")


def progress_box(progress, csrf=''):
    pct = round(progress["done"] * 100 / progress["total"]) if progress["total"] else 0
    return (f"<div id=\"progress\" data-csrf=\"{esc(csrf)}\"><div class=\"bar\"><i style=\"width:{pct}%\"></i></div>"
            f"<p class=\"ptext meta\">{esc(progress['state'])} — "
            f"{progress['done']}/{progress['total']}</p></div>")


def _lines_html(model):
    """بيانات الكارت: السعر عريض أحمر أقصى يمين الكارت، والكود أقصى
    يساره، والمقاسات بينهما. الصفحة عربية من اليمين، فأول عنصر في
    الصف هو الأيمن وآخر عنصر بهامش تلقائي هو الأيسر."""
    display = list(model.get("display") or [])
    price_lines = []
    for p in model.get("prices") or []:
        line = p.get("display")
        if not line:  # كاش قديم بلا سطر سعر: سطر العرض اللي فيه القيمة
            line = next((d for d in display
                         if str(p["value"]) in d
                         and d != model.get("size_display")), str(p["value"]))
        price_lines.append(line)
    if model.get("merged_id") and display:
        price_lines = display[:1]
    size_line = model.get("size_display")
    if not size_line and model.get("folder") == "احذية":
        size_line = next((d for d in display
                          if d not in price_lines
                          and "Size" in d), None)
    code_line = None
    for line in display:
        if line in price_lines or line == size_line:
            continue
        code_line = line
        break
    if code_line is None and model.get("code") and model.get("folder") != "دهب":
        code_line = str(model["code"])
    if not size_line and model.get("folder") == "احذية" and model.get("sizes"):
        size_line = " ".join(str(x) for x in model["sizes"])
    parts = []
    if price_lines:
        parts.append("<span class=\"price-lines\">" + "".join(
            f"<span class=\"price-line\">{esc(line)}</span>"
            for line in price_lines) + "</span>")
    if size_line:
        parts.append(f"<span class=\"size-line\">{esc(size_line)}</span>")
    if code_line:
        parts.append(f"<span class=\"code-line\">{esc(code_line)}</span>")
    if not parts:  # موديل بلا بيانات مستخرجة: سطوره كما هي
        parts = [f"<span>{esc(line)}</span>" for line in display]
    return "".join(parts)


def _card(model, site_price, csrf, back):
    thumbs = model.get("thumb_files") or (
        [model["thumb_file"]] if model.get("thumb_file") else [])
    if thumbs:
        imgs = "".join(f"<img src=\"/thumb/{quote(t)}\" alt=\"\">" for t in thumbs[:4])
        photo = (f"<a class=\"photo\" href=\"{esc(model.get('link') or '#')}\" "
                 f"target=\"_blank\" rel=\"noopener\">"
                 f"<span class=\"thumbs{' multi' if len(thumbs)>1 else ''}\">{imgs}</span>"
                 f"<span class=\"count\">صور: {len(model.get('photo_msg_ids') or [])}</span></a>")
    else:
        photo = ("<div class=\"photo\"><div class=\"noimg\">بلا صورة</div>"
                 f"<span class=\"count\">صور: {len(model.get('photo_msg_ids') or [])}</span></div>")
    lines = _lines_html(model)
    incomplete = model["status"] == "review" or not model.get("prices")
    add_rule = ""
    if incomplete and not model.get("merged_id"):
        add_rule = (f"<a class=\"btn secondary\" href=\"/add-rule?channel={model['channel_id']}"
                    f"&msg={model.get('msg_id') or ''}&back={quote(back)}\">أضف قاعدة</a>")
    # لا نماذج متداخلة أبدًا: كل أزرار الكارت داخل نموذج الشبكة الواحد
    # وتوجَّه بـ formaction، فلا يكسر المتصفح ملكية أي زر.
    ignore = ""
    if not model.get("merged_id") and (model.get("caption") or "").strip():
        ignore = (f"<div class=\"ignore-row\">"
                  f"<button class=\"secondary ignore-btn\" type=\"submit\" "
                  f"formaction=\"/ignore-text\" name=\"ignore_key\" "
                  f"value=\"{esc(model['key'])}\">تجاهل النص</button></div>")
    if model.get("merged_id"):
        action = (f"<button class=\"secondary\" type=\"submit\" "
                  f"formaction=\"/unmerge\" name=\"merge_id\" "
                  f"value=\"{esc(model['merged_id'])}\">فك الضم</button>")
        pick = ""
    else:
        action = add_rule
        # اختيار الضم لموديلات الدهب فقط، أقصى يسار الكارت جنب نص التاجر
        pick = (f"<label class=\"pick\"><input type=\"checkbox\" name=\"pick\" "
                f"value=\"{esc(model['key'])}\"> اختيار للضم</label>"
                if model.get("folder") == "دهب" else "")
    return (
        f"<div class=\"card\">{photo}"
        f"<div class=\"card-head\"><span class=\"badge {model['status']}\">{STATUS_AR[model['status']]}</span>"
        f"<span class=\"meta\">{esc(model.get('channel_name') or '')}</span></div>"
        f"<div class=\"lines\">{lines}</div>"
        f"<div class=\"card-controls\">"
        f"<div class=\"site-price\"><span>سعر الموقع</span>"
        f"<input type=\"number\" inputmode=\"numeric\" name=\"price_{esc(model['key'])}\" "
        f"value=\"{esc(site_price or '')}\" placeholder=\"جنيه\"></div></div>"
        + (f"<div class=\"row\">{action}</div>" if action else "")
        + f"<div class=\"card-foot\"><details><summary>نص التاجر</summary>"
          f"<pre>{esc(model.get('caption') or '')}</pre>{ignore}</details>{pick}</div>"
        f"</div>")


def models_grid(models, site_prices, csrf, back):
    """شبكة كارتين جنب بعض داخل نموذج واحد: ضم المحدد + حفظ أسعار الموقع."""
    if not models:
        return "<p class=\"meta\">لا موديلات بعد — حدّث القنوات من صفحة القنوات والتحديث.</p>"
    cards = "".join(_card(m, site_prices.get(m["key"]), csrf, back) for m in models)
    # الضم للدهب فقط: شريط الضم لا يظهر أصلًا بلا موديلات دهب
    merge_bar = ""
    if any(m.get("folder") == "دهب" and not m.get("merged_id") for m in models):
        merge_bar = (f"<button type=\"submit\" name=\"action\" value=\"merge\">"
                     f"ضم المحدد في موديل واحد</button>"
                     f"<input type=\"number\" inputmode=\"numeric\" name=\"merge_price\" "
                     f"placeholder=\"سعر الضم لو اختلف\" style=\"max-width:170px\">")
    return (
        f"<form method=\"post\" action=\"/models-action\">"
        f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
        f"<input type=\"hidden\" name=\"back\" value=\"{esc(back)}\">"
        f"<div class=\"row\">{merge_bar}"
        f"<button class=\"secondary\" type=\"submit\" name=\"action\" value=\"prices\">"
        f"حفظ أسعار الموقع</button></div>"
        f"<div class=\"grid\">{cards}</div></form>")


def render_digest(models, folder, site_prices, csrf, progress):
    tabs = "".join(
        f"<a class=\"btn {'secondary' if folder != f else ''}\" href=\"/?folder={quote(f)}\">{esc(f)}</a>"
        for f in ("الكل",) + FOLDERS)
    back = f"/?folder={folder}"
    return page("الموديلات",
                f"<h2>الموديلات</h2>{progress_box(progress, csrf)}"
                f"<div class=\"row\">{tabs}</div>"
                + models_grid(models, site_prices, csrf, back))


def _days_input(days):
    return (f"<label>عدد أيام التحديث</label>"
            f"<input type=\"number\" name=\"days\" min=\"1\" max=\"30\" "
            f"inputmode=\"numeric\" value=\"{esc(days)}\" style=\"max-width:140px\">"
            f"<p class=\"meta\">يجيب كل البوستات والموديلات خلال المدة دي، "
            f"من غير حد بعدد بوستات.</p>")


def render_preview(channels, selected, models, site_prices, csrf, progress, days=1):
    options = "".join(
        f"<option value=\"{c.id}\" {'selected' if selected and c.id == selected.id else ''}>"
        f"{esc(c.folder)} — {esc(c.name)}</option>"
        for c in sorted(channels.values(), key=lambda c: (c.folder, c.name)))
    body = (f"<h2>المعاينة</h2>{progress_box(progress, csrf)}"
            f"<form method=\"get\" action=\"/preview\"><label>القناة</label>"
            f"<select name=\"channel\">{options}</select>"
            f"<div class=\"row\"><button type=\"submit\">اعرض</button></div></form>")
    if selected:
        body += (f"<form method=\"post\" action=\"/refresh\">"
                 f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
                 f"<input type=\"hidden\" name=\"channels\" value=\"{selected.id}\">"
                 f"<input type=\"hidden\" name=\"back\" value=\"/preview?channel={selected.id}\">"
                 f"{_days_input(days)}"
                 f"<div class=\"row\"><button type=\"submit\">حدّث القناة دي</button></div></form>"
                 f"<h2>{esc(selected.name)}</h2>"
                 + models_grid(models, site_prices, csrf,
                               f"/preview?channel={selected.id}"))
    return page("المعاينة", body)


def render_channels(channels, access, csrf, progress, days=1):
    parts = [f"<h2>القنوات والتحديث</h2>{progress_box(progress, csrf)}"]
    if access:
        ok = sum(1 for s in access["channels"].values() if s["ok"])
        parts.append(f"<p class=\"meta\">قنوات في فولدرها ويمكن الوصول لها: <b>{ok}/88</b></p>")
    parts.append(
        f"<div class=\"row\">"
        f"<form method=\"post\" action=\"/check\"><input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
        f"<button class=\"secondary\" type=\"submit\">تحقق من القنوات الـ88</button></form>"
        f"<form method=\"post\" action=\"/refresh-stop\"><input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
        f"<button class=\"danger\" type=\"submit\">وقف التحديث</button></form></div>")
    parts.append(f"<form method=\"post\" action=\"/refresh\">"
                 f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
                 f"{_days_input(days)}"
                 f"<div class=\"row\">"
                 f"<button type=\"submit\" name=\"scope\" value=\"all\">تحديث الكل</button>"
                 f"<button type=\"submit\" name=\"scope\" value=\"selected\">حدّث المحدد بس</button></div>")
    for folder in FOLDERS:
        chans = [c for c in channels.values() if c.folder == folder]
        parts.append(f"<h2>{esc(folder)} ({len(chans)})</h2>")
        for ch in chans:
            st = (access or {}).get("channels", {}).get(str(ch.id))
            badge = ("<span class=\"small\">غير مُتحقق</span>" if st is None else
                     "<span class=\"ok\">✓</span>" if st["ok"] else
                     f"<span class=\"bad\">✗ {esc(st['note'])}</span>")
            parts.append(
                f"<div class=\"chan\"><label><input type=\"checkbox\" name=\"channels\" "
                f"value=\"{ch.id}\"><a href=\"/preview?channel={ch.id}\">{esc(ch.name)}</a></label>"
                f"<span>{badge}</span></div>")
    parts.append("</form>")
    return page("القنوات والتحديث", "".join(parts))


def render_add_rule(channel, caption, csrf, back, msg_id, result=None, shapes=None):
    shapes = shapes or {}
    fields = ("price",) if channel.folder == "دهب" else ("price", "code", "sizes")
    inputs = "".join(
        f"<label>خانة {FIELD_AR[f]} — الزق شكل التاجر زي ما كاتبه، سطر لكل شكل</label>"
        f"<textarea name=\"{f}\" rows=\"2\">{esc(shapes.get(f) or '')}</textarea>"
        for f in fields)
    tried = ""
    if result is not None:
        lines = _lines_html({**result, "folder": channel.folder})
        tried = (f"<div class=\"card\"><span class=\"badge {result['status']}\">"
                 f"{STATUS_AR[result['status']]}</span><div class=\"lines\">{lines}</div></div>")
    return page("أضف قاعدة",
                f"<h2>أضف قاعدة — {esc(channel.name)}</h2>"
                f"<details open><summary>نص التاجر</summary><pre>{esc(caption)}</pre></details>"
                f"{tried}"
                f"<form method=\"post\" action=\"/add-rule\">"
                f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
                f"<input type=\"hidden\" name=\"channel\" value=\"{channel.id}\">"
                f"<input type=\"hidden\" name=\"msg\" value=\"{esc(msg_id or '')}\">"
                f"<input type=\"hidden\" name=\"back\" value=\"{esc(back)}\">"
                f"{inputs}<div class=\"row\">"
                f"<button class=\"secondary\" type=\"submit\" name=\"action\" value=\"try\">جرّب</button>"
                f"<button type=\"submit\" name=\"action\" value=\"save\">احفظ</button>"
                f"<a class=\"btn secondary\" href=\"{esc(back)}\">رجوع</a></div></form>")


def render_more(settings, user_rules, channels, csrf, update_msg="",
                ignored_texts=None):
    rule_rows = "".join(
        f"<div class=\"chan\"><span>{esc(channels[int(r['channel_id'])].name if int(r['channel_id']) in channels else r['channel_id'])}"
        f" — {FIELD_AR[r['field']]}: {esc(r['shape'])}</span>"
        f"<form method=\"post\" action=\"/delete-rule\">"
        f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
        f"<input type=\"hidden\" name=\"rule_id\" value=\"{esc(r['id'])}\">"
        f"<button class=\"danger\" type=\"submit\">حذف</button></form></div>"
        for r in user_rules) or "<p class=\"meta\">لا قواعد مضافة بعد.</p>"
    ignored_rows = "".join(
        f"<div class=\"chan\"><span>{esc(e.get('channel_name') or e['channel_id'])}"
        f" — {esc(e['text'])}</span>"
        f"<form method=\"post\" action=\"/unignore-text\">"
        f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
        f"<input type=\"hidden\" name=\"entry_id\" value=\"{esc(e['id'])}\">"
        f"<button class=\"secondary\" type=\"submit\">إلغاء التجاهل</button></form></div>"
        for e in ignored_texts or []) or "<p class=\"meta\">لا نصوص متجاهلة بعد.</p>"
    return page("المزيد",
                f"<h2>المزيد</h2>"
                f"<form method=\"post\" action=\"/settings\">"
                f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
                f"<label>عدد أيام تحديث القنوات</label>"
                f"<input type=\"number\" name=\"refresh_days\" min=\"1\" max=\"30\" "
                f"value=\"{esc(settings.get('refresh_days', 1))}\">"
                f"<p class=\"meta\">التحديث يجيب كل البوستات والموديلات خلال المدة دي، والحكم بعدد الأيام فقط.</p>"
                f"<div class=\"row\"><button type=\"submit\">حفظ الإعدادات</button></div></form>"
                f"<h2>تحديث البرنامج</h2><p class=\"meta\">الإصدار الحالي {esc(VERSION)}. "
                f"التحديث من هنا على طول، وإعداداتك واتصالك بتيليجرام محفوظة.</p>"
                f"{('<p class=meta>' + esc(update_msg) + '</p>') if update_msg else ''}"
                f"<div class=\"row\">"
                f"<form method=\"post\" action=\"/update-check\">"
                f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
                f"<button type=\"submit\">تحقق من تحديث</button></form>"
                f"<form method=\"post\" action=\"/update-apply\">"
                f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
                f"<button type=\"submit\">حدّث دلوقتي</button></form></div>"
                f"<h2>قواعدي المضافة</h2>{rule_rows}"
                f"<h2>النصوص المتجاهلة</h2>{ignored_rows}")
