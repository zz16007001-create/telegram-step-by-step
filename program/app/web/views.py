"""عرض الواجهة: كريمي وأخضر غامق زي صفحة المراجعة النهائية، كارتين جنب بعض.

الكارت بلا شرح بجانب الاستخراجات: سطور التاجر كما كُتبت، عدد الصور
على الصورة من تحت، الضغط على الصورة لبوست تيليجرام، زر الكابشن
الأصلي مخفي، خانة سعر الموقع، علامة اختيار للضم، وزر أضف قاعدة
للموديل المراجعة أو الناقص. الدهب سعر فقط بلا كود ولا مقاسات.
"""
import html
from urllib.parse import quote

from app.config import (BAG_CATS, COLOUR_HEX, FOLDERS, GOLD_CATS,
                        REVIEW_COLOURS, SHOE_CATS, VERSION)
from app.rules.user_rules import FIELD_AR

STATUS_AR = {"accepted": "مقبول", "review": "مراجعة", "excluded": "مستبعد"}

CSS = """
*{box-sizing:border-box}body{font-family:system-ui,sans-serif;margin:0;background:#f7f3ea;color:#2b2b26}
header{background:linear-gradient(135deg,#2f5d3a,#3d7350);color:#fff;padding:6px 12px;
display:flex;align-items:baseline;gap:8px}
header h1{font-size:16px;margin:0}header p{margin:0;font-size:11px;opacity:.92}
nav.bottom-nav{position:fixed;bottom:0;left:0;right:0;z-index:50;display:flex;
background:#fff;border-top:1px solid #e3dccb;box-shadow:0 -3px 12px rgba(74,59,34,.16);
padding:4px 2px calc(4px + env(safe-area-inset-bottom))}
nav.bottom-nav a{flex:1;color:#2f5d3a;font-weight:700;text-decoration:none;
display:flex;flex-direction:column;align-items:center;gap:1px;font-size:11px;
padding:3px 0;border-radius:10px}
nav.bottom-nav a.on{background:#eef0e4}
nav.bottom-nav svg{width:26px;height:26px;filter:drop-shadow(0 2px 2px rgba(43,43,38,.35))}
main{padding:6px 8px 84px;max-width:900px;margin:auto}h2{font-size:16px;margin:8px 0 6px}
.sticky-bar{position:sticky;top:0;z-index:40;background:#f7f3ea;display:flex;gap:6px;
align-items:center;padding:6px 0;flex-wrap:nowrap}
.sticky-bar .btn{padding:7px 12px;font-size:13px}
.sticky-bar .finish-btn{margin-inline-start:auto;padding:8px 16px}
.action-row{display:flex;gap:6px;align-items:center;margin:6px 0;flex-wrap:nowrap}
.action-row>button,.action-row>details{flex:1}
.action-row button{width:100%;padding:8px 6px;font-size:13px}
.merge-menu{position:relative}
.merge-menu summary{cursor:pointer;background:#eef0e4;color:#2f5d3a;font-weight:700;
border-radius:10px;padding:8px 6px;font-size:13px;text-align:center;list-style:none}
.merge-menu .merge-box{display:flex;gap:6px;margin-top:6px}
.merge-menu .merge-box input{flex:1}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.card{background:#fff;border:1px solid #e3dccb;border-radius:12px;padding:6px;overflow:hidden}
.photo{position:relative;display:block}.photo img{width:100%;aspect-ratio:4/5;object-fit:cover;border-radius:8px;background:#efe9da;display:block}
.noimg{aspect-ratio:4/5;display:flex;align-items:center;justify-content:center;background:#efe9da;border-radius:10px;color:#7a7568}
.count{position:absolute;bottom:8px;inset-inline-start:8px;background:rgba(43,43,38,.82);color:#fff;
padding:2px 10px;border-radius:999px;font-size:13px;font-weight:700}
.badge{display:inline-block;padding:1px 8px;border-radius:999px;font-size:11px;font-weight:700}
.card-head{display:flex;justify-content:space-between;align-items:center;gap:6px;margin:6px 2px 2px}
.accepted{background:#e0f2e4;color:#146c2e}.review{background:#fff3cd;color:#8a6d00}.excluded{background:#f3d9d9;color:#8c1d1d}
.lines{display:flex;flex-wrap:wrap;gap:0 12px;justify-content:space-between;align-items:flex-start;font-size:14px;line-height:1.55;font-weight:600;word-break:break-word;margin:0 2px}
.price-lines{display:flex;flex-direction:column;align-items:flex-start}
.price-line{color:#d92d20;font-weight:800}
.code-line{margin-inline-start:auto;text-align:left}
.size-line{margin-inline:auto}
.meta{font-size:12px;color:#7a7568;line-height:1.5}
button,.btn{background:#2f5d3a;color:#fff;border:0;border-radius:10px;padding:9px 14px;font-size:14px;
font-weight:700;cursor:pointer;display:inline-block;text-decoration:none}
button.secondary,.btn.secondary{background:#eef0e4;color:#2f5d3a}
button.danger{background:#d92d20}input,select,textarea{font-size:15px;padding:8px;border:1px solid #d8d0bc;border-radius:8px;width:100%}
label{font-size:14px;font-weight:600;display:block;margin:10px 0 4px}
details{margin-top:4px}summary{cursor:pointer;color:#2f5d3a;font-weight:700;font-size:13px}
pre{white-space:pre-wrap;word-break:break-word;background:#fbf8f1;border:1px solid #efe9da;border-radius:8px;
padding:10px;font-family:inherit;font-size:14px;line-height:1.7}
.chan{display:flex;justify-content:space-between;gap:10px;align-items:center;padding:10px 12px;background:#fff;
border:1px solid #e3dccb;border-radius:10px;margin:6px 0}.chan label{margin:0;display:flex;gap:8px;align-items:center}
.chan input{width:auto}.ok{color:#146c2e}.bad{color:#8c1d1d}.small{font-size:13px;color:#7a7568}
.bar{height:14px;background:#efe9da;border-radius:999px;overflow:hidden;margin:8px 0}
.bar i{display:block;height:100%;background:#2f5d3a;width:0;transition:width .4s}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:10px 0}
.pick{display:flex;gap:4px;align-items:center;font-size:13px;font-weight:600;margin:0}.pick input{width:auto}
.card-foot{position:relative;margin-top:4px}.card-foot details{margin-top:0}
.card-foot .pick{position:absolute;left:0;top:1px}
.ignore-row{display:flex;margin-top:6px}
button.ignore-btn{margin-inline-start:auto;padding:4px 10px;font-size:12px;border-radius:8px}
.card-controls{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:6px}
.site-price{display:flex;gap:4px;align-items:center;flex:1;min-width:130px;font-size:13px;font-weight:600}.site-price input{flex:1;padding:6px;font-size:14px}
.pill{display:inline-block;padding:2px 12px;border-radius:999px;font-weight:700;font-size:14px}
.pill.blue{background:#dbe7fb;color:#1c4ed8}.pill.green{background:#dcefe0;color:#146c2e}
.pill.red{background:#fbe3e0;color:#d92d20}.pill.beige{background:#efe6d2;color:#4a3b22}
.rev-card{background:#fbf8f1;border:1px solid #e3dccb;border-radius:16px;padding:10px;margin:12px 0}
.rev-head{display:flex;justify-content:space-between;align-items:flex-start;gap:8px}
.rev-name{font-size:19px;font-weight:800;margin:0}
.cat-row{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}
.cat-btn{background:#fff;color:#2b2b26;border:1px solid #e3dccb;border-radius:12px;padding:5px 8px;
display:flex;flex-direction:column;align-items:center;gap:2px;font-size:12px;min-width:52px}
.cat-btn img{width:26px;height:26px;object-fit:contain}
.cat-btn.on{background:#2f5d3a;color:#fff;border-color:#2f5d3a}
.photo-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.photo-card{background:#fff;border-radius:12px;padding:5px;box-shadow:0 2px 8px rgba(74,59,34,.16);position:relative}
.photo-card img{width:100%;aspect-ratio:1/1;object-fit:cover;border-radius:8px;display:block}
.photo-card .num{position:absolute;top:10px;inset-inline-start:10px;background:rgba(43,43,38,.8);
color:#fff;border-radius:999px;padding:0 8px;font-size:12px;font-weight:700}
button.exclude{position:absolute;top:6px;inset-inline-end:6px;background:#d92d20;color:#fff;
width:34px;height:34px;border-radius:50%;padding:0;font-size:17px;line-height:1}
.colour-btn{width:100%;margin-top:5px;background:#fff;color:#2b2b26;border:1px solid #e3dccb;
display:flex;align-items:center;gap:7px;justify-content:center}
.dot{width:18px;height:18px;border-radius:50%;border:1px solid #999;display:inline-block;flex:none}
.colour-menu{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-top:6px}
.colour-menu button{background:#fff;color:#2b2b26;border:1px solid #e3dccb;padding:6px 2px;
display:flex;flex-direction:column;align-items:center;gap:3px;font-size:12px}
.colour-menu button.on{outline:2px solid #2f5d3a}
.size-row{display:flex;gap:6px;flex-wrap:wrap}.size-row label{margin:0}
.size-row input{display:none}.size-row span{display:inline-block;padding:7px 12px;border-radius:999px;
border:1px solid #d8d0bc;background:#fff;font-weight:700}
.size-row input:checked+span{background:#2f5d3a;color:#fff}
.approve-bar{position:sticky;bottom:64px;background:#f7f3ea;padding:6px 0}
.approve-bar button{width:100%;padding:11px}
button.selected-btn{background:#f97316;color:#fff}
.thumbs{display:grid;grid-template-columns:1fr;gap:4px}.thumbs.multi{grid-template-columns:1fr 1fr}.thumbs img{width:100%}
"""

JS = """
// كل فعل (اختر موديل، اختر لون…) إرسال نموذج يرجع لنفس الصفحة:
// احفظ موضع التمرير قبل الإرسال واستعده بعد الرجوع، فلا يرجع
// المستخدم لأول الصفحة بعد كل فعل.
if('scrollRestoration' in history) history.scrollRestoration='manual';
function scrollKey(){ return 'scroll:'+location.pathname+location.search; }
function saveScroll(){
  try{ sessionStorage.setItem(scrollKey(), String(window.scrollY)); }catch(e){}
}
function restoreScroll(){
  try{
    const y=sessionStorage.getItem(scrollKey());
    if(y!==null){ sessionStorage.removeItem(scrollKey());
      window.scrollTo(0, parseInt(y,10)||0); }
  }catch(e){}
}
document.addEventListener('submit', saveScroll, true);
document.addEventListener('DOMContentLoaded', restoreScroll);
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
      if(reloadOnce) setTimeout(()=>{ saveScroll(); location.reload(); },600);
    }
  }catch(e){ setTimeout(pollProgress,1500); }
}
document.addEventListener('DOMContentLoaded',pollProgress);
let revState=null;
async function pollReview(){
  const box=document.getElementById('review-state'); if(!box) return;
  try{
    const r=await fetch('/api/review-state'); const t=await r.text();
    if(revState===null) revState=t;
    else if(t!==revState && !document.querySelector('details[open]')){ saveScroll(); location.reload(); }
  }catch(e){}
  setTimeout(pollReview,4000);
}
document.addEventListener('DOMContentLoaded',pollReview);
"""


def esc(x):
    return html.escape(str(x if x is not None else ""), quote=True)


# أيقونات الشريط السفلي: رسم بتدرج وظل يعطي إحساسًا ثلاثي الأبعاد
_NAV_ICONS = {
    "digest": ("<svg viewBox=\"0 0 24 24\"><defs><linearGradient id=\"g1\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\">"
               "<stop offset=\"0\" stop-color=\"#7fb069\"/><stop offset=\"1\" stop-color=\"#2f5d3a\"/></linearGradient></defs>"
               "<rect x=\"3\" y=\"3\" width=\"8\" height=\"8\" rx=\"2\" fill=\"url(#g1)\"/>"
               "<rect x=\"13\" y=\"3\" width=\"8\" height=\"8\" rx=\"2\" fill=\"#e9c46a\"/>"
               "<rect x=\"3\" y=\"13\" width=\"8\" height=\"8\" rx=\"2\" fill=\"#f4a261\"/>"
               "<rect x=\"13\" y=\"13\" width=\"8\" height=\"8\" rx=\"2\" fill=\"url(#g1)\"/></svg>"),
    "preview": ("<svg viewBox=\"0 0 24 24\"><defs><linearGradient id=\"g2\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\">"
                "<stop offset=\"0\" stop-color=\"#a8dadc\"/><stop offset=\"1\" stop-color=\"#457b9d\"/></linearGradient></defs>"
                "<circle cx=\"11\" cy=\"11\" r=\"7\" fill=\"url(#g2)\"/>"
                "<circle cx=\"11\" cy=\"11\" r=\"3.2\" fill=\"#fff\"/>"
                "<rect x=\"15.5\" y=\"15.5\" width=\"6\" height=\"3\" rx=\"1.5\" "
                "transform=\"rotate(45 18.5 17)\" fill=\"#2f5d3a\"/></svg>"),
    "review": ("<svg viewBox=\"0 0 24 24\"><defs><linearGradient id=\"g3\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\">"
               "<stop offset=\"0\" stop-color=\"#f4a261\"/><stop offset=\"1\" stop-color=\"#e76f51\"/></linearGradient></defs>"
               "<rect x=\"4\" y=\"3\" width=\"16\" height=\"18\" rx=\"3\" fill=\"url(#g3)\"/>"
               "<path d=\"M8 12.5l2.6 2.6L16 9.5\" stroke=\"#fff\" stroke-width=\"2.6\" "
               "fill=\"none\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/></svg>"),
    "channels": ("<svg viewBox=\"0 0 24 24\"><defs><linearGradient id=\"g4\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\">"
                 "<stop offset=\"0\" stop-color=\"#b583d6\"/><stop offset=\"1\" stop-color=\"#6d3b8a\"/></linearGradient></defs>"
                 "<path d=\"M21 3L10 14M21 3l-6.5 18-3.7-7.3L3.5 10z\" fill=\"url(#g4)\"/></svg>"),
    "more": ("<svg viewBox=\"0 0 24 24\"><defs><linearGradient id=\"g5\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\">"
             "<stop offset=\"0\" stop-color=\"#e9c46a\"/><stop offset=\"1\" stop-color=\"#c99700\"/></linearGradient></defs>"
             "<circle cx=\"5\" cy=\"12\" r=\"2.6\" fill=\"url(#g5)\"/>"
             "<circle cx=\"12\" cy=\"12\" r=\"2.6\" fill=\"url(#g5)\"/>"
             "<circle cx=\"19\" cy=\"12\" r=\"2.6\" fill=\"url(#g5)\"/></svg>"),
}
_NAV = (("/", "digest", "digest"), ("/preview", "المعاينة", "preview"),
        ("/review", "المراجعة", "review"),
        ("/channels", "القنوات", "channels"), ("/more", "المزيد", "more"))


def page(title, body):
    nav = "".join(
        f"<a class=\"{'on' if title == label else ''}\" href=\"{href}\">"
        f"{_NAV_ICONS[key]}<span>{label}</span></a>"
        for href, label, key in _NAV)
    return (f"<!DOCTYPE html><html lang=\"ar\" dir=\"rtl\"><head><meta charset=\"utf-8\">"
            f"<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<title>{esc(title)}</title><style>{CSS}</style></head><body>"
            f"<header><h1>شوزي</h1>"
            f"<p>{esc(title)} — الإصدار {esc(VERSION)}</p></header>"
            f"<main>{body}</main>"
            f"<nav class=\"bottom-nav\">{nav}</nav>"
            f"<script>{JS}</script></body></html>")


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
    chosen = model.get("selected")
    select_btn = (
        f"<button class=\"{'selected-btn' if chosen else 'secondary'}\" type=\"submit\" "
        f"formaction=\"/select-toggle\" name=\"select_key\" "
        f"value=\"{esc(model['key'])}\">{'تم الاختيار' if chosen else 'اختر'}</button>")
    return (
        f"<div class=\"card\">{photo}"
        f"<div class=\"card-head\"><span class=\"badge {model['status']}\">{STATUS_AR[model['status']]}</span>"
        f"<span class=\"meta\">{esc(model.get('channel_name') or '')}</span></div>"
        f"<div class=\"lines\">{lines}</div>"
        f"<div class=\"card-controls\">"
        f"<div class=\"site-price\"><span>سعر الموقع</span>"
        f"<input type=\"number\" inputmode=\"numeric\" name=\"price_{esc(model['key'])}\" "
        f"value=\"{esc(site_price or '')}\" placeholder=\"جنيه\"></div>{select_btn}</div>"
        + (f"<div class=\"row\">{action}</div>" if action else "")
        + f"<div class=\"card-foot\"><details><summary>نص التاجر</summary>"
          f"<pre>{esc(model.get('caption') or '')}</pre>{ignore}</details>{pick}</div>"
        f"</div>")


def models_grid(models, site_prices, csrf, back, sticky_finish=False):
    """شبكة كارتين جنب بعض داخل نموذج واحد. الضم مخفي في قائمة
    بالضغط، وحفظ الأسعار وخلصت جنب بعض في صف واحد مضغوط؛ وفي
    digest زر خلصت في الشريط الثابت فوق مع أزرار الأقسام."""
    if not models:
        return "<p class=\"meta\">لا موديلات بعد — حدّث القنوات من صفحة القنوات والتحديث.</p>"
    cards = "".join(_card(m, site_prices.get(m["key"]), csrf, back) for m in models)
    # الضم للدهب فقط ومخفي في قائمة تشتغل بالضغط
    merge_menu = ""
    if any(m.get("folder") == "دهب" and not m.get("merged_id") for m in models):
        merge_menu = (f"<details class=\"merge-menu\"><summary>الضم</summary>"
                      f"<div class=\"merge-box\">"
                      f"<input type=\"number\" inputmode=\"numeric\" name=\"merge_price\" "
                      f"placeholder=\"سعر الضم لو اختلف\">"
                      f"<button type=\"submit\" name=\"action\" value=\"merge\">"
                      f"ضم المحدد في موديل واحد</button></div></details>")
    finish = ("" if sticky_finish else
              f"<button type=\"submit\" name=\"action\" value=\"finish\">"
              f"خلصت — المراجعة</button>")
    return (
        f"<form id=\"models-form\" method=\"post\" action=\"/models-action\">"
        f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
        f"<input type=\"hidden\" name=\"back\" value=\"{esc(back)}\">"
        f"<div class=\"action-row\">{merge_menu}"
        f"<button class=\"secondary\" type=\"submit\" name=\"action\" value=\"prices\">"
        f"حفظ أسعار الموقع</button>{finish}</div>"
        f"<div class=\"grid\">{cards}</div></form>")


def render_digest(models, folder, site_prices, csrf, progress):
    if folder not in FOLDERS:
        folder = FOLDERS[0]
    tabs = "".join(
        f"<a class=\"btn {'secondary' if folder != f else ''}\" href=\"/?folder={quote(f)}\">{esc(f)}</a>"
        for f in FOLDERS)
    back = f"/?folder={folder}"
    sticky = (f"<div class=\"sticky-bar\">{tabs}"
              f"<button class=\"finish-btn\" type=\"submit\" form=\"models-form\" "
              f"name=\"action\" value=\"finish\">خلصت</button></div>")
    return page("digest",
                f"{progress_box(progress, csrf)}{sticky}"
                + models_grid(models, site_prices, csrf, back,
                              sticky_finish=True))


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
                ignored_texts=None, ai_msg=None):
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
                f"<h2>مفاتيح الذكاء</h2>"
                f"<p class=\"meta\">المفتاح الواحد بيشتغل على النموذجين، وبيتحفظ على هاتفك بس.</p>"
                f"<label>المفتاح</label>"
                f"<input type=\"password\" name=\"gemini_key\" autocomplete=\"off\" "
                f"placeholder=\"{'محفوظ — اكتب جديد بس لو هتغيره' if settings.get('gemini_key') else 'حط المفتاح هنا'}\">"
                f"<label>اسم النموذج الأضعف — الاسم والقسم</label>"
                f"<input type=\"text\" name=\"light_model\" dir=\"ltr\" "
                f"value=\"{esc(settings.get('light_model', ''))}\" placeholder=\"Gemini 3.5 Flash Lite\">"
                f"<label>اسم النموذج الأقوى — المجمعة وصورة لكل لون</label>"
                f"<input type=\"text\" name=\"strong_model\" dir=\"ltr\" "
                f"value=\"{esc(settings.get('strong_model', ''))}\" placeholder=\"Gemini 3.8 Flash\">"
                f"<label>مفتاح البديلة التانية — اختياري</label>"
                f"<input type=\"password\" name=\"backup_key\" autocomplete=\"off\" "
                f"placeholder=\"{'محفوظ — اكتب جديد بس لو هتغيره' if settings.get('backup_key') else 'اختياري'}\">"
                f"<label>اسم نموذج البديلة التانية — اختياري</label>"
                f"<input type=\"text\" name=\"backup_model\" dir=\"ltr\" "
                f"value=\"{esc(settings.get('backup_model', ''))}\">"
                f"<label>معرف حساب كلاودفلير — البديلة بتاعتك</label>"
                f"<input type=\"text\" name=\"cf_account_id\" dir=\"ltr\" "
                f"value=\"{esc(settings.get('cf_account_id', ''))}\">"
                f"<label>رمز وصول كلاودفلير</label>"
                f"<input type=\"password\" name=\"cf_token\" autocomplete=\"off\" "
                f"placeholder=\"{'محفوظ — اكتب جديد بس لو هتغيره' if settings.get('cf_token') else 'حط الرمز هنا'}\">"
                f"<label>اسم نموذج كلاودفلير</label>"
                f"<input type=\"text\" name=\"cf_model\" dir=\"ltr\" "
                f"value=\"{esc(settings.get('cf_model', ''))}\" "
                f"placeholder=\"@cf/google/gemma-4-26b-a4b-it\">"
                f"<h2>بيانات الموقع</h2>"
                f"<p class=meta>بيانات مدير الموقع للرفع، بتتحفظ على هاتفك بس وما بتظهرش.</p>"
                f"<label>بريد مدير الموقع</label>"
                f"<input type=text name=site_admin_email dir=ltr "
                f"value=\"{esc(settings.get('site_admin_email', ''))}\">"
                f"<label>كلمة سر مدير الموقع</label>"
                f"<input type=password name=site_admin_password autocomplete=off "
                f"placeholder=\"{'محفوظة — اكتب جديدة بس لو هتغيرها' if settings.get('site_admin_password') else 'حط كلمة السر هنا'}\">"
                f"{''.join('<p class=meta>' + esc(line) + '</p>' for line in ai_msg or [])}"
                f"<div class=\"row\"><button type=\"submit\">حفظ الإعدادات</button>"
                f"<button class=\"secondary\" type=\"submit\" formaction=\"/ai-test\">"
                f"اختبر المفاتيح والنماذج</button></div></form>"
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


# ---------- صفحة المراجعة بالتصميم النهائي المعتمد ----------

CAT_ICON = {
    "كوتشي": "sub-kotshi.png", "شوز": "sub-shoes.png",
    "هيلز": "sub-heels.png", "صابو": "sub-sabo.png",
    "سليبر": "sub-slipper.png", "هاف بوت": "sub-halfboot.png",
    "شنط باك": "icon-bag.png", "شنط كروس": "sub-bag-cross.png",
    "شنط شولدر": "sub-bag-shoulder.png", "شنط هاند": "icon-bag.png",
    "بوك & محفظة": "sub-wallet.png", "خاتم": "sub-gold-ring.png",
    "سلسلة": "sub-gold-necklace.png", "إسورة": "sub-gold-bracelet.png",
    "حلق": "sub-gold-earring.png"}
CAT_SHORT = {"هيلز": "هيل", "شنط باك": "باك", "شنط كروس": "كروس",
             "شنط شولدر": "شولدر", "شنط هاند": "هاند",
             "بوك & محفظة": "بوك"}


def _dot(colour):
    hexv = COLOUR_HEX.get(colour, "#cbd5e1")
    frame = "border:2px solid #2b2b26" if colour == "أبيض" else ""
    return f"<span class=\"dot\" style=\"background:{hexv};{frame}\"></span>"


def _review_photo(item, photo, colours, csrf):
    key = esc(item["key"])
    gold = item["folder"] == "دهب"
    colour_btn = ""
    if not gold:
        current = photo.get("colour") or ""
        menu = "".join(
            f"<button type=\"submit\" formaction=\"/review-photo\" "
            f"name=\"colour\" value=\"{photo['i']}|{esc(c)}\" "
            f"class=\"{'on' if c == current else ''}\">{_dot(c)}{esc(c)}</button>"
            for c in colours)
        colour_btn = (
            f"<details><summary class=\"colour-btn btn\">"
            f"{_dot(current) if current else ''}{esc(current or 'اختر اللون')}</summary>"
            f"<div class=\"colour-menu\">{menu}</div>"
            f"<div class=\"row\"><input name=\"custom_colour\" "
            f"placeholder=\"لون تاني؟ اكتب اسمه\">"
            f"<button class=\"secondary\" type=\"submit\" "
            f"formaction=\"/review-photo\" name=\"colour\" value=\"{photo['i']}|__custom__\">"
            f"اعتمد</button></div></details>")
    return (
        f"<div class=\"photo-card\">"
        f"<img src=\"/orig/{quote(photo['img800'])}\" alt=\"\">"
        f"<span class=\"num\">{photo['i']}</span>"
        f"<button class=\"exclude\" type=\"submit\" formaction=\"/review-photo\" "
        f"name=\"exclude\" value=\"{photo['i']}\" title=\"استبعد\">✕</button>"
        f"{colour_btn}</div>")


def render_review(items, site_prices, csrf, custom_colours, problems_fn):
    if not items:
        return page("المراجعة",
                    "<h2>المراجعة</h2><p class=\"meta\">لا موديلات مختارة بعد — "
                    "اختر من digest أو المعاينة، والتحليل يبدأ من أول اختيار.</p>")
    colours = list(REVIEW_COLOURS) + [c for c in custom_colours
                                      if c not in REVIEW_COLOURS]
    done = sum(1 for x in items if x.get("approved"))
    failed = [x for x in items if "failed" in (x.get("light"), x.get("strong"))]
    retry_all = ""
    if failed:
        retry_all = (f"<form method=\"post\" action=\"/review-retry\">"
                     f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
                     f"<div class=\"row\"><button class=\"secondary\" type=\"submit\">"
                     f"أعد تحليل اللي وقع ({len(failed)})</button></div></form>")
    parts = [f"<h2>المراجعة</h2><p class=\"meta\">"
             f"<span class=\"pill beige\">اعتمدت {done} من {len(items)}</span></p>"
             f"{retry_all}<div id=\"review-state\"></div>"]
    for item in items:
        key = esc(item["key"])
        cats = {"احذية": SHOE_CATS, "شنط": BAG_CATS,
                "دهب": GOLD_CATS}.get(item["folder"], ())
        cat_btns = "".join(
            f"<button class=\"cat-btn {'on' if item.get('category') == c else ''}\" "
            f"type=\"submit\" formaction=\"/review-data\" name=\"category\" "
            f"value=\"{esc(c)}\"><img src=\"/cat/{CAT_ICON[c]}\" alt=\"\">"
            f"{esc(CAT_SHORT.get(c, c))}</button>" for c in cats)
        sizes = item.get("sizes") or []
        sizes_pill = (f"<span class=\"pill green\">{esc('، '.join(str(x) for x in sizes))}</span>"
                      if sizes else "")
        price = site_prices.get(item["key"]) or ""
        status = ("معتمد ✓" if item.get("approved") else
                  "جاهز" if item["light"] == "done" and item["strong"] == "done"
                  else "بيتحلل…" if "pending" in (item["light"], item["strong"])
                  else "يدوي — التحليل وقع")
        visible = [p for p in item["photos"] if p.get("state") != "excluded"]
        photos_html = "".join(_review_photo(item, p, colours, csrf)
                              for p in visible)
        undo = (f"<div class=\"row\"><button class=\"secondary\" type=\"submit\" "
                f"formaction=\"/review-undo\">رجوع ({len(item['excluded_order'])})"
                f"</button></div>" if item["excluded_order"] else "")
        size_btns = ""
        if item["folder"] == "احذية":
            size_btns = ("<label>المقاسات</label><div class=\"size-row\">" + "".join(
                f"<label><input type=\"checkbox\" name=\"size\" value=\"{n}\" "
                f"{'checked' if n in sizes else ''}><span>{n}</span></label>"
                for n in range(37, 44)) + "</div>")
        probs = problems_fn(item)
        parts.append(
            f"<form method=\"post\" action=\"/review-approve\" class=\"rev-card\">"
            f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
            f"<input type=\"hidden\" name=\"key\" value=\"{key}\">"
            f"<div class=\"rev-head\"><p class=\"rev-name\">"
            f"{esc(item.get('name') or 'الاسم لسه بيتحلل')}</p>"
            f"<details><summary class=\"btn secondary\">وصف التاجر</summary>"
            f"<pre>{esc(item.get('caption') or '')}</pre></details></div>"
            + (f"<p><span class=\"pill blue\">{esc(item['code'])}</span></p>"
               if item.get("code") else "")
            + (f"<p>{sizes_pill}</p>" if sizes_pill else "")
            + f"<p><span class=\"pill red\">{esc(price)} جنيه</span> "
              f"<span class=\"meta\">{esc(status)}</span></p>"
              f"<div class=\"cat-row\">{cat_btns}</div>"
            + (f"<p class=\"bad\">خطأ جلب الصور: {esc(item['error'])}</p>"
               if item.get("error") else "")
            + (f"<p class=\"bad\">خطأ الاسم والقسم: {esc(item['light_error'])}</p>"
               if item.get("light_error") else "")
            + (f"<p class=\"bad\">خطأ المجمعة والألوان: {esc(item['strong_error'])}</p>"
               if item.get("strong_error") else "")
            + (f"<div class=\"row\"><button class=\"secondary\" type=\"submit\" "
               f"formaction=\"/review-retry\">أعد تحليل الموديل ده</button></div>"
               if "failed" in (item.get("light"), item.get("strong")) else "")
            + (f"<div class=\"photo-grid\">{photos_html}</div>{undo}"
               if item["photos_ready"] else
               "<p class=\"meta\">الصور الأصلية لسه بتتجاب…</p>")
            + f"<details><summary>عدّل البيانات</summary>"
              f"<label>الاسم</label><input name=\"name\" value=\"{esc(item.get('name') or '')}\">"
              f"<label>الكود</label><input name=\"code\" value=\"{esc(item.get('code') or '')}\">"
              f"<label>سعر الموقع</label><input type=\"number\" name=\"site_price\" "
              f"value=\"{esc(price)}\">{size_btns}"
              f"<label>مقاسات/أبعاد مكتوبة</label><input name=\"sizes_text\" "
              f"value=\"{esc('، '.join(str(x) for x in sizes))}\">"
              f"<div class=\"row\"><button class=\"secondary\" type=\"submit\" "
              f"formaction=\"/review-data\">حفظ البيانات</button></div></details>"
            + (f"<p class=\"bad\">{esc('؛ '.join(probs))}</p>" if probs else "")
            + (f"<p class=\"ok\">اترفع على الموقع: "
               f"<a href=\"{esc(item['uploaded_link'])}\" target=_blank "
               f"rel=noopener>افتح المنتج</a></p>"
               if item.get("uploaded_link") else
               f"<div class=row><button type=submit "
               f"formaction=/review-upload>ارفع على الموقع</button></div>"
               if item.get("approved") else "")
            + f"<details><summary>احذف الموديل من الاختيارات</summary>"
              f"<p class=meta>هيتشال من المراجعة والاختيارات خالص.</p>"
              f"<button class=danger type=submit formaction=/review-remove>"
              f"تأكيد حذف الموديل</button></details>"
            + f"<div class=\"approve-bar\"><button type=\"submit\">"
              f"{'معتمد ✓' if item.get('approved') else 'اعتمد الموديل'}</button></div>"
              f"</form>")
    return page("المراجعة", "".join(parts))
