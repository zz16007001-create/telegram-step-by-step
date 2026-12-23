"""عرض الواجهة: كريمي وأخضر غامق زي صفحة المراجعة النهائية، كارتين جنب بعض.

الكارت بلا شرح بجانب الاستخراجات: سطور التاجر كما كُتبت، عدد الصور
على الصورة من تحت، الضغط على الصورة لبوست تيليجرام، زر الكابشن
الأصلي مخفي، خانة سعر الموقع، علامة اختيار للضم، وزر أضف قاعدة
للموديل المراجعة أو الناقص. الدهب سعر فقط بلا كود ولا مقاسات.
"""
import html
from datetime import datetime
from urllib.parse import quote

from app.config import (BAG_CATS, COLOUR_HEX, FOLDERS, GOLD_CATS,
                        REVIEW_COLOURS, SHOE_CATS, VERSION)
from app.rules.user_rules import FIELD_AR

STATUS_AR = {"accepted": "مقبول", "review": "مراجعة", "excluded": "مستبعد"}

CSS = """
*{box-sizing:border-box}body{font-family:system-ui,sans-serif;margin:0;background:#f7f3ea;color:#2b2b26}
header{background:linear-gradient(135deg,#2f5d3a,#3d7350);color:#fff;padding:6px 12px;
display:flex;align-items:baseline;gap:8px}
header h1{font-size:16px;margin:0}header img.logo{width:36px;height:36px;border-radius:50%;object-fit:cover;background:#fff;flex:none}header p{margin:0;font-size:11px;opacity:.92}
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
.size-line{margin-inline-start:auto;text-align:left;color:#1c4ed8;font-weight:800}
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
.rev-pills{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin:6px 0}
.rev-name-row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.rev-side{display:flex;flex-direction:column;gap:6px;align-items:stretch;min-width:118px}
button.delete-model{background:#d92d20;width:100%}
.rev-side summary{text-align:center}
.picker-row{display:flex;gap:8px;align-items:flex-start;margin:8px 0}
.picker{flex:1;background:#fff;border:1px solid #d8d0bc;border-radius:12px;padding:8px 10px;margin:0}
.picker>summary{font-size:15px;padding:4px 0}
.picker details{border-top:1px solid #efe9da;padding:4px 0;margin:0}
.picker details summary{font-size:14px;padding:5px 0}
.chan-row{display:flex;gap:8px;align-items:center;padding:4px 2px;font-size:14px;font-weight:600}
.chan-row input{width:auto;margin:0}
.days-row{display:flex;gap:8px;align-items:flex-end;flex-wrap:wrap;margin:8px 0}
.days-row .days-field{flex:0 0 130px}.days-row label{margin:0 0 4px}
.filter-card{background:#fff;border:1px solid #d8d0bc;border-radius:12px;padding:2px 10px;margin:4px 0}
.filter-card>summary{font-size:13px;padding:3px 0;line-height:1.35;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.folder-tabs{display:flex;gap:6px;margin:6px 0}
.folder-tabs label{flex:1;margin:0}
.folder-tabs input{display:none}
.folder-tabs span{display:block;text-align:center;background:#eef0e4;color:#2f5d3a;border-radius:10px;padding:7px 4px;font-weight:800;font-size:14px}
.folder-tabs input:checked+span{background:#2f5d3a;color:#fff}
.date-row{display:flex;gap:6px;align-items:flex-end;margin:6px 0}
.date-row label{flex:1;margin:0;font-size:13px}
.date-row input{padding:6px;font-size:14px}
.quick-row,.filter-actions{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0}
.quick-row button,.filter-actions button{flex:1;padding:7px 4px;font-size:13px}
.chan-list{max-height:300px;overflow:auto;border-top:1px solid #efe9da;margin-top:4px}
.last-update{font-size:12px;color:#7a7568;margin:4px 0}
details.card-details{background:#fff;border:1px solid #e3dccb;border-radius:12px;padding:10px 12px;margin:10px 0}
details.card-details>summary{font-size:16px}
.settings-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.settings-grid label{margin:4px 0 3px;font-size:13px}
.upload-card{background:#fff;border:1px solid #e3dccb;border-radius:12px;padding:10px;margin:8px 0;
display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap}
a.upload-link{background:#f97316;color:#fff;border-radius:10px;padding:9px 16px;
font-weight:800;text-decoration:none;display:inline-block}
.state-uploading{background:#fff3cd;color:#8a6d00}.state-uploaded{background:#e0f2e4;color:#146c2e}
.state-failed{background:#f3d9d9;color:#8c1d1d}
#toast{position:fixed;bottom:84px;inset-inline:16px;z-index:99;background:#2b2b26;color:#fff;
border-radius:12px;padding:11px 14px;font-weight:700;text-align:center;display:none;
box-shadow:0 6px 20px rgba(0,0,0,.3)}
.thumbs{display:grid;grid-template-columns:1fr;gap:4px}.thumbs.multi{grid-template-columns:1fr 1fr}.thumbs img{width:100%}
"""

JS = """
// لا إعادة تحميل بعد أي فعل أبدًا: الفعل يتنفذ في الخلفية ويتحدث
// مكانه بس، فلا رعشة ولا رجوع لأول الصفحة، والحفظ زي ما هو.
function toast(msg){
  let t=document.getElementById('toast');
  if(!t){ t=document.createElement('div'); t.id='toast'; document.body.appendChild(t); }
  t.textContent=msg; t.style.display='block';
  clearTimeout(t._h); t._h=setTimeout(()=>t.style.display='none',3500);
}
function inputScope(i){
  // نطاق الخانة هو موديلها نفسه: مفتاح الكارت اللي هي فيه، فخانات
  // الاسم/الكود/السعر/المقاسات بنفس الاسم في كروت مختلفة لا
  // تخلط قيمها ببعضها أبدًا مهما اتغير ترتيب الكروت أو عددها.
  const card=i.closest('[data-key]');
  if(card) return card.dataset.key;
  const form=i.closest('form');
  const key=form?form.querySelector('input[name=key]'):null;
  return key?key.value:'page';
}
document.addEventListener('input',(e)=>{
  if(e.target.matches&&e.target.matches('main input[name]'))
    e.target.dataset.dirty='1';
},true);
function captureInputs(){
  // اللي اتعدل بيد صاحب البرنامج بس هو اللي يتحفظ عبر التحديث؛
  // غير المعدل ييجي طازج من الخادم ببيانات موديله المستخرجة،
  // فلا قيمة قديمة تغطي اسمًا أو كودًا أو مقاسات وصلت بعدين.
  const vals={}, checks={}, seen={};
  document.querySelectorAll('main input[name]').forEach(i=>{
    if(!i.dataset.dirty) return;
    const scope=inputScope(i);
    const n=(seen[scope+'|'+i.name]=(seen[scope+'|'+i.name]||0)+1);
    if(i.type==='checkbox'||i.type==='radio')
      checks[scope+'|'+i.name+'|'+i.value]=i.checked;
    else if(i.type!=='hidden'&&i.type!=='password')
      vals[scope+'|'+i.name+'#'+n]=i.value;
  });
  return {vals,checks};
}
function restoreInputs(cap){
  const seen={};
  document.querySelectorAll('main input[name]').forEach(i=>{
    const scope=inputScope(i);
    const n=(seen[scope+'|'+i.name]=(seen[scope+'|'+i.name]||0)+1);
    if(i.type==='checkbox'||i.type==='radio'){
      const k=scope+'|'+i.name+'|'+i.value;
      if(k in cap.checks){ i.checked=cap.checks[k]; i.dataset.dirty='1'; }
    } else if(i.type!=='hidden'&&i.type!=='password'
              && (scope+'|'+i.name+'#'+n) in cap.vals
              && document.activeElement!==i){
      i.value=cap.vals[scope+'|'+i.name+'#'+n]; i.dataset.dirty='1';
    }
  });
}
async function swapMain(url){
  const y=window.scrollY, cap=captureInputs();
  const r=await fetch(url,{headers:{'X-Ajax':'1'}});
  const text=await r.text();
  const doc=new DOMParser().parseFromString(text,'text/html');
  const fresh=doc.querySelector('main');
  if(!fresh) return;
  document.querySelector('main').innerHTML=fresh.innerHTML;
  const hp=doc.querySelector('header p');
  if(hp) document.querySelector('header p').textContent=hp.textContent;
  restoreInputs(cap); window.scrollTo(0,y);
  pollProgress(); pollReview(); pollUpload();
}
function formDataWith(form, submitter){
  const fd=new FormData(form);
  if(submitter&&submitter.name) fd.set(submitter.name, submitter.value||'');
  return fd;
}
// آخر زر اتضغط: متصفحات قديمة لا تعطي e.submitter، وبدونه يضيع
// formaction واسم الزر فيروح الطلب لمكان غلط و«الزر ما يعملش حاجة».
let lastSubmitter=null;
document.addEventListener('click',(e)=>{
  const b=e.target.closest('button[type=submit],input[type=submit]');
  if(b) lastSubmitter=b;
},true);
document.addEventListener('submit', async (e)=>{
  const form=e.target;
  const submitter=e.submitter||lastSubmitter;
  lastSubmitter=null;
  if(form.dataset.noajax) return;
  e.preventDefault();
  // formAction بلا خاصية formaction يرجع رابط الصفحة نفسها، لا وجهة
  // النموذج، فالوجهة من الخاصية المكتوبة أو من النموذج نفسه فقط.
  const written=submitter&&submitter.getAttribute('formaction');
  // form.action نفسه يضيع لو في زر اسمه action (يخفي الخاصية)،
  // فالوجهة والطريقة من الخاصيات المكتوبة في الصفحة مباشرة.
  const action=new URL(written||form.getAttribute('action')||location.pathname,
                       location.href).href;
  const method=(form.getAttribute('method')||'get').toLowerCase();
  try{
    if(method==='get'){
      const fd=formDataWith(form,submitter);
      const url=action.split('?')[0]+'?'+new URLSearchParams(fd).toString();
      await swapMain(url); history.pushState(null,'',url); return;
    }
    // جسم الطلب بصيغة النماذج العادية اللي الخادم بيقراها. إرسال
    // FormData الخام يروح multipart فلا يلاقي الخادم رمز الحماية
    // ويرفض كل زر بصمت — ده كان سبب «الأزرار مش شغالة».
    const r=await fetch(action,{method:'POST',headers:{'X-Ajax':'1'},
      body:new URLSearchParams(formDataWith(form,submitter))});
    const ctype=r.headers.get('content-type')||'';
    if(!ctype.includes('application/json')){
      const text=await r.text();
      if(!r.ok){ toast('تعذر التنفيذ ('+r.status+'): '
        +text.replace(/<[^>]*>/g,' ').trim().slice(0,140)); return; }
      const doc=new DOMParser().parseFromString(text,'text/html');
      const fresh=doc.querySelector('main');
      if(fresh){ const y=window.scrollY;
        document.querySelector('main').innerHTML=fresh.innerHTML;
        window.scrollTo(0,y); pollProgress(); pollReview(); pollUpload(); }
      return;
    }
    const data=await r.json();
    if(!data.ok){ toast(data.error||'حصلت مشكلة'); return; }
    const name=submitter?submitter.name:'';
    const act=submitter?submitter.value:'';
    if(act==='finish'&&data.redirect){ location.href=data.redirect; return; }
    if(name==='select_key'&&submitter){
      const on=data.selected;
      submitter.textContent=on?'تم الاختيار':'اختر';
      submitter.className=on?'selected-btn':'secondary'; return;
    }
    if(name==='colour'&&submitter){
      const det=submitter.closest('details');
      if(det){ const sum=det.querySelector('summary');
        let colour=act.split('|')[1];
        if(colour==='__custom__'){
          const input=det.querySelector('input[name=custom_colour]');
          colour=input?input.value.trim():'';
        }
        if(colour) sum.textContent=colour;
        det.removeAttribute('open');
        const card=submitter.closest('.photo-card');
        let next=card?card.nextElementSibling:null;
        while(next&&!next.querySelector('details summary'))
          next=next.nextElementSibling;
        if(next) next.querySelector('details summary').scrollIntoView(
          {block:'center',behavior:'smooth'});
      }
      return;
    }
    if(name==='exclude'){
      // تحديث مكانه بس عشان زر «رجوع» يظهر فورًا بعد الاستبعاد
      await swapMain(location.pathname+location.search); return;
    }
    if(name==='category'&&submitter){
      submitter.parentElement.querySelectorAll('.cat-btn')
        .forEach(b=>b.classList.toggle('on',b===submitter)); return;
    }
    if(action.includes('/review-remove')||action.includes('/review-upload')){
      await swapMain(location.pathname+location.search);
      toast(action.includes('upload')?'راح لحالة الرفع':'اتحذف الموديل');
      return;
    }
    if(name==='ignore_key'||action.includes('/unmerge')
       ||action.includes('/delete-rule')||action.includes('/unignore-text')
       ||action.includes('/review-undo')||action.includes('/review-retry')){
      await swapMain(location.pathname+location.search);
      if(name==='ignore_key') toast('اتجاهل النص');
      return;
    }
    if(act==='prices'&&submitter){
      const old=submitter.textContent; submitter.textContent='اتحفظت ✓';
      setTimeout(()=>submitter.textContent=old,1800); return;
    }
    if(action.includes('/refresh')&&!action.includes('stop')){
      toast('بدأ التحديث');
      if(data.redirect) history.pushState(null,'',data.redirect);
      pollProgress(); return;
    }
    if(action.includes('/refresh-stop')){ toast('بيوقف التحديث'); return; }
    if(action.includes('/settings')){ toast('اتحفظت الإعدادات ✓'); return; }
    if(action.includes('/review-data')){
      const det=form.querySelector('details[open]');
      if(det) det.removeAttribute('open');
      toast('اتحفظت البيانات ✓'); return;
    }
    if(action.includes('/review-approve')){
      if(submitter) submitter.textContent='معتمد ✓';
      await swapMain(location.pathname+location.search); return;
    }
    if(data.redirect){ await swapMain(data.redirect);
      history.pushState(null,'',data.redirect); }
  }catch(err){ toast('تعذر التنفيذ: '+err.message); }
});
function relTime(epoch){
  if(!epoch) return 'لسه ما حصلش تحديث';
  const diff=Math.max(0,Math.floor(Date.now()/1000)-epoch);
  const when=new Date(epoch*1000).toLocaleTimeString('ar-EG',
    {hour:'numeric',minute:'2-digit'});
  let ago;
  if(diff<90) ago='من لحظات';
  else if(diff<3600) ago='من '+Math.round(diff/60)+' دقيقة';
  else if(diff<86400) ago='من '+Math.round(diff/3600)+' ساعة';
  else ago='من '+Math.round(diff/86400)+' يوم';
  return 'آخر تحديث '+ago+' ('+when+')';
}
let progressTimer=null, sawRunning=false;
async function pollProgress(){
  const box=document.getElementById('progress'); if(!box) return;
  clearTimeout(progressTimer);
  try{
    const r=await fetch('/api/progress'); const p=await r.json();
    const running=p.state==='running';
    box.querySelector('.bar-wrap').style.display=running?'':'none';
    box.querySelector('.last-update').style.display=running?'none':'';
    box.querySelector('.last-update').textContent=relTime(p.last_update);
    if(running){
      sawRunning=true;
      const pct=p.total?Math.round(p.done*100/p.total):0;
      box.querySelector('i').style.width=pct+'%';
      box.querySelector('.ptext').textContent=
        'بيحدّث: '+(p.current||'')+' — '+p.done+'/'+p.total+
        (p.errors&&p.errors.length?' — أخطاء: '+p.errors.length:'');
      if(!box.querySelector('form[action="/refresh-stop"]')){
        const f=document.createElement('form');
        f.method='post'; f.action='/refresh-stop';
        f.innerHTML='<input type="hidden" name="token">'
          +'<input type="hidden" name="back">'
          +'<button class="danger" type="submit">وقف التحديث</button>';
        f.querySelector('[name=token]').value=box.dataset.csrf||'';
        f.querySelector('[name=back]').value=
          location.pathname+location.search;
        box.querySelector('.bar-wrap').appendChild(f);
      }
      progressTimer=setTimeout(pollProgress,800);
    } else if(sawRunning&&(p.state==='done'||p.state==='stopped')){
      sawRunning=false;
      try{ await fetch('/api/progress-ack',{method:'POST',
        headers:{'Content-Type':'application/x-www-form-urlencoded','X-Ajax':'1'},
        body:new URLSearchParams({token:box.dataset.csrf||''})}); }catch(e){}
      toast(p.state==='done'?'انتهى التحديث':'وقف التحديث');
      if(!document.querySelector('details[open]'))
        await swapMain(location.pathname+location.search);
    }
  }catch(e){ progressTimer=setTimeout(pollProgress,2000); }
}
let revState=null, revTimer=null;
async function pollReview(){
  const box=document.getElementById('review-state'); if(!box) return;
  clearTimeout(revTimer);
  try{
    const r=await fetch('/api/review-state'); const t=await r.text();
    if(revState===null) revState=t;
    else if(t!==revState&&!document.querySelector('details[open]')
            &&!(document.activeElement
                &&['INPUT','TEXTAREA'].includes(document.activeElement.tagName))){
      revState=t; await swapMain(location.pathname+location.search);
    }
  }catch(e){}
  revTimer=setTimeout(pollReview,4000);
}
let uploadTimer=null;
async function pollUpload(){
  const box=document.getElementById('upload-state'); if(!box) return;
  clearTimeout(uploadTimer);
  try{
    const r=await fetch('/api/upload-state'); const rows=await r.json();
    let anyUploading=false;
    rows.forEach(row=>{
      const card=box.querySelector('[data-key="'+CSS.escape(row.key)+'"]');
      if(!card) return;
      if(row.upload_state==='uploading') anyUploading=true;
      const badge=card.querySelector('.upload-badge');
      const labels={uploading:'بيترفع…',uploaded:'اترفع ✓',failed:'وقع الرفع'};
      if(badge){ badge.textContent=labels[row.upload_state]||row.upload_state;
        badge.className='badge upload-badge state-'+row.upload_state; }
      const link=card.querySelector('.upload-link');
      if(link&&row.uploaded_link){ link.href=row.uploaded_link;
        link.style.display=''; }
      const err=card.querySelector('.upload-error');
      if(err) err.textContent=row.upload_error||'';
      const retry=card.querySelector('.upload-retry');
      if(retry) retry.style.display=row.upload_state==='failed'?'':'none';
    });
    if(anyUploading) uploadTimer=setTimeout(pollUpload,2000);
  }catch(e){ uploadTimer=setTimeout(pollUpload,3000); }
}
document.addEventListener('DOMContentLoaded',()=>{
  pollProgress(); pollReview(); pollUpload();
});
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
    "upload": ("<svg viewBox=\"0 0 24 24\"><defs><linearGradient id=\"g4\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\">"
               "<stop offset=\"0\" stop-color=\"#b583d6\"/><stop offset=\"1\" stop-color=\"#6d3b8a\"/></linearGradient></defs>"
               "<path d=\"M12 3l5 5h-3v7h-4V8H7z\" fill=\"url(#g4)\"/>"
               "<rect x=\"4\" y=\"18\" width=\"16\" height=\"3\" rx=\"1.5\" fill=\"#2f5d3a\"/></svg>"),
    "more": ("<svg viewBox=\"0 0 24 24\"><defs><linearGradient id=\"g5\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\">"
             "<stop offset=\"0\" stop-color=\"#e9c46a\"/><stop offset=\"1\" stop-color=\"#c99700\"/></linearGradient></defs>"
             "<circle cx=\"5\" cy=\"12\" r=\"2.6\" fill=\"url(#g5)\"/>"
             "<circle cx=\"12\" cy=\"12\" r=\"2.6\" fill=\"url(#g5)\"/>"
             "<circle cx=\"19\" cy=\"12\" r=\"2.6\" fill=\"url(#g5)\"/></svg>"),
}
_NAV = (("/", "digest", "digest"), ("/preview", "المعاينة", "preview"),
        ("/review", "المراجعة", "review"),
        ("/upload-status", "حالة الرفع", "upload"),
        ("/more", "المزيد", "more"))


def page(title, body):
    nav = "".join(
        f"<a class=\"{'on' if title == label else ''}\" href=\"{href}\">"
        f"{_NAV_ICONS[key]}<span>{label}</span></a>"
        for href, label, key in _NAV)
    return (f"<!DOCTYPE html><html lang=\"ar\" dir=\"rtl\"><head><meta charset=\"utf-8\">"
            f"<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<link rel=\"icon\" href=\"/cat/shoozy-logo.jpg\">"
            f"<title>{esc(title)}</title><style>{CSS}</style></head><body>"
            f"<header><img class=\"logo\" src=\"/cat/shoozy-logo.jpg\" alt=\"شوزي\">"
            f"<h1>شوزي</h1>"
            f"<p>{esc(title)} — الإصدار {esc(VERSION)}</p></header>"
            f"<main>{body}</main>"
            f"<nav class=\"bottom-nav\">{nav}</nav>"
            f"<script>{JS}</script></body></html>")


def _rel_update(epoch):
    import time as _time
    if not epoch:
        return "لسه ما حصلش تحديث"
    diff = max(0, int(_time.time()) - int(epoch))
    when = _time.strftime("%I:%M %p", _time.localtime(epoch))
    if diff < 90:
        ago = "من لحظات"
    elif diff < 3600:
        ago = f"من {round(diff / 60)} دقيقة"
    elif diff < 86400:
        ago = f"من {round(diff / 3600)} ساعة"
    else:
        ago = f"من {round(diff / 86400)} يوم"
    return f"آخر تحديث {ago} ({when})"


def progress_box(progress, csrf='', back='/'):
    """شريط التحديث يظهر وقت تحديث شغال بس، وبداله جملة آخر تحديث."""
    running = progress.get("state") == "running"
    pct = round(progress["done"] * 100 / progress["total"]) \
        if progress.get("total") else 0
    stop = (f"<form method=\"post\" action=\"/refresh-stop\">"
            f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
            f"<input type=\"hidden\" name=\"back\" value=\"{esc(back)}\">"
            f"<button class=\"danger\" type=\"submit\">وقف التحديث</button></form>"
            if running else "")
    return (f"<div id=\"progress\" data-csrf=\"{esc(csrf)}\">"
            f"<div class=\"bar-wrap\" style=\"display:{'' if running else 'none'}\">"
            f"<div class=\"bar\"><i style=\"width:{pct}%\"></i></div>"
            f"<p class=\"ptext meta\">بيحدّث: {esc(progress.get('current') or '')}"
            f" — {progress.get('done', 0)}/{progress.get('total', 0)}</p>{stop}</div>"
            f"<p class=\"last-update\" style=\"display:{'none' if running else ''}\">"
            f"{esc(_rel_update(progress.get('last_update')))}</p></div>")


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


def _card(model, site_price, back):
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


def models_grid(models, site_prices, csrf, back,
                show_prices=True, form_id='models-form', empty_text=None):
    """شبكة كارتين جنب بعض داخل نموذج واحد. الضم مخفي في قائمة
    بالضغط. حفظ أسعار الموقع في digest بس، وخلصت في شريطه الثابت؛
    المعاينة بلا خلصت وبلا حفظ أسعار."""
    cards = "".join(_card(m, site_prices.get(m["key"]), back)
                    for m in models)
    merge_menu = ""
    if any(m.get("folder") == "دهب" and not m.get("merged_id")
           for m in models):
        merge_menu = (f"<details class=\"merge-menu\"><summary>الضم</summary>"
                      f"<div class=\"merge-box\">"
                      f"<input type=\"number\" inputmode=\"numeric\" name=\"merge_price\" "
                      f"placeholder=\"سعر الضم لو اختلف\">"
                      f"<button type=\"submit\" name=\"action\" value=\"merge\">"
                      f"ضم المحدد في موديل واحد</button></div></details>")
    prices_btn = (f"<button class=\"secondary\" type=\"submit\" name=\"action\" "
                  f"value=\"prices\">حفظ أسعار الموقع</button>"
                  if show_prices else "")
    action_row = (f"<div class=\"action-row\">{merge_menu}{prices_btn}</div>"
                  if merge_menu or prices_btn else "")
    empty = ("" if models else
             f"<p class=\"meta\">{esc(empty_text or 'لا موديلات هنا.')}</p>")
    return (
        f"<form id=\"{esc(form_id)}\" method=\"post\" action=\"/models-action\">"
        f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
        f"<input type=\"hidden\" name=\"back\" value=\"{esc(back)}\">"
        f"{action_row}{empty}<div class=\"grid\">{cards}</div></form>")


def _batch_label(batch, queue=0, next_at=None):
    """سطر دفعة digest: ميعادها ونطاق بوستاتها، واللي وراها،
    والميعاد الجاي لو ما فيش دفعة دلوقتي."""
    def fmt(value):
        try:
            when = datetime.fromisoformat(str(value))
        except (TypeError, ValueError):
            return str(value or "")
        hour = when.hour % 12 or 12
        suffix = "صباحًا" if when.hour < 12 else "عصرًا" if when.hour < 18 else "مساءً"
        return f"{hour} {suffix} {when:%d/%m}"
    if not batch:
        return (f"<p class=\"meta\">لا دفعة دلوقتي — الدفعة الجاية "
                f"{esc(fmt(next_at))}.</p>")
    label = (f"دفعة {fmt(batch.get('window_end'))} — بوستات من "
             f"{fmt(batch.get('window_start'))} لحد "
             f"{fmt(batch.get('window_end'))}")
    if not batch.get("fetched_at"):
        label += " — بتتجاب دلوقتي"
    if batch.get("errors"):
        label += f" — {len(batch['errors'])} قناة وقعت في الجلب"
    if queue:
        label += f" — ووراها {queue} دفعة في الطابور"
    return f"<p class=\"meta\">{esc(label)}</p>"


def render_digest(models, folder, site_prices, csrf, progress,
                  batch=None, queue=0, next_at=None):
    if folder not in FOLDERS:
        folder = FOLDERS[0]
    tabs = "".join(
        f"<a class=\"btn {'secondary' if folder != f else ''}\" href=\"/?folder={quote(f)}\">{esc(f)}</a>"
        for f in FOLDERS)
    back = f"/?folder={folder}"
    sticky = (f"<div class=\"sticky-bar\">{tabs}"
              f"<button class=\"finish-btn\" type=\"submit\" form=\"models-form\" "
              f"name=\"action\" value=\"finish\">خلصت</button></div>")
    empty = ("الدفعة بتتجاب دلوقتي…" if batch and not batch.get("fetched_at")
             else "لا موديلات في الدفعة دي في القسم ده.")
    return page("digest",
                f"{progress_box(progress, csrf, back)}"
                f"{_batch_label(batch, queue, next_at)}{sticky}"
                + models_grid(models, site_prices, csrf, back,
                              empty_text=empty))


FOLDER_LABELS = {"احذية": "أحذية", "شنط": "شنط", "دهب": "دهب صيني"}


def render_preview(channels, selected, models_by_channel, site_prices,
                   csrf, progress, days=1, folder="احذية",
                   date_from="", date_to="", saved_ids=None):
    """المعاينة بفلتر عرض مضغوط يفتح بالضغط: قسم أحذية/شنط/دهب
    صيني يجيب قسمه بس، مدة من تاريخ إلى تاريخ، وقناة أو عدة
    قنوات. التحديث للمختارة أو القسم كله أو الكل، والموديلات
    بالتوالي قناة قناة. الفلتر محفوظ فلا يختفي لو خرج ورجع."""
    if folder not in FOLDERS:
        folder = FOLDERS[0]
    selected_ids = [c.id for c in selected]
    saved_ids = list(saved_ids if saved_ids is not None else selected_ids)
    params = [("applied", "1"), ("folder", folder),
              ("from", date_from), ("to", date_to)]
    params += [("channel", str(i)) for i in saved_ids]
    back = "/preview?" + "&".join(f"{k}={quote(str(v))}" for k, v in params)
    tabs = "".join(
        f"<label><input type=\"radio\" name=\"folder\" value=\"{esc(f)}\" "
        f"{'checked' if f == folder else ''} onchange=\"this.form.submit()\">"
        f"<span>{esc(FOLDER_LABELS[f])}</span></label>" for f in FOLDERS)
    chans = sorted((c for c in channels.values() if c.folder == folder),
                   key=lambda c: c.name)
    rows = "".join(
        f"<label class=\"chan-row\"><input type=\"checkbox\" name=\"channel\" "
        f"value=\"{c.id}\" {'checked' if c.id in saved_ids else ''}>"
        f"{esc(c.name)}</label>" for c in chans)
    # قنوات أقسام تانية مختارة قبل كده تفضل محفوظة ولو مش ظاهرة هنا
    hidden_saved = "".join(
        f"<input type=\"hidden\" name=\"channel\" value=\"{i}\">"
        for i in saved_ids
        if i in channels and channels[i].folder != folder)
    total = sum(len(models_by_channel.get(c.id, [])) for c in selected)
    summary = (f"فلتر العرض — {FOLDER_LABELS[folder]} • "
               f"من {date_from} إلى {date_to} • "
               f"{len(selected_ids)} قناة • {total} موديل")
    quick = "".join(
        f"<button class=\"secondary\" type=\"button\" "
        f"onclick=\"setRange({n})\">{label}</button>"
        for n, label in ((0, "اليوم"), (1, "يومين"), (6, "أسبوع"),
                         (29, "شهر")))
    body = (f"<h2>المعاينة</h2>{progress_box(progress, csrf, back)}"
            f"<form id=\"preview-filter\" method=\"get\" action=\"/preview\">"
            f"<input type=\"hidden\" name=\"applied\" value=\"1\">{hidden_saved}"
            f"<details class=\"filter-card\"><summary>{esc(summary)}</summary>"
            f"<div class=\"folder-tabs\">{tabs}</div>"
            f"<div class=\"date-row\">"
            f"<label>من تاريخ<input type=\"date\" id=\"date-from\" "
            f"name=\"from\" value=\"{esc(date_from)}\" required></label>"
            f"<label>إلى تاريخ<input type=\"date\" id=\"date-to\" "
            f"name=\"to\" value=\"{esc(date_to)}\" required></label></div>"
            f"<div class=\"quick-row\">{quick}</div>"
            f"<div class=\"filter-actions\">"
            f"<button class=\"secondary\" type=\"button\" "
            f"onclick=\"markSection()\">علّم على قنوات القسم كله</button>"
            f"<button type=\"submit\">اعرض</button></div>"
            f"<div class=\"chan-list\">{rows}</div>"
            f"</details></form>"
            "<script>"
            "function iso(d){return d.toISOString().slice(0,10)}"
            "function setRange(n){const t=new Date();const f=new Date();"
            "f.setDate(t.getDate()-n);"
            "document.getElementById('date-from').value=iso(f);"
            "document.getElementById('date-to').value=iso(t)}"
            "function markSection(){document.querySelectorAll("
            "'#preview-filter .chan-row input').forEach(c=>c.checked=true)}"
            "</script>")
    hidden = "".join(f"<input type=\"hidden\" name=\"channels\" value=\"{i}\">"
                     for i in selected_ids)
    update_btn = (f"<button type=\"submit\" name=\"scope\" value=\"selected\">"
                  f"{'حدّث القناة' if len(selected_ids) <= 1 else 'حدّث القنوات المختارة'}"
                  f"</button>" if selected_ids else "")
    body += (f"<form method=\"post\" action=\"/refresh\">"
             f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
             f"<input type=\"hidden\" name=\"back\" value=\"{esc(back)}\">{hidden}"
             f"<input type=\"hidden\" name=\"folder\" value=\"{esc(folder)}\">"
             f"<input type=\"hidden\" name=\"from\" value=\"{esc(date_from)}\">"
             f"<input type=\"hidden\" name=\"to\" value=\"{esc(date_to)}\">"
             f"<div class=\"filter-actions\">{update_btn}"
             f"<button class=\"secondary\" type=\"submit\" name=\"scope\" "
             f"value=\"folder\">حدّث القسم ده</button>"
             f"<button class=\"secondary\" type=\"submit\" name=\"scope\" "
             f"value=\"all\">حدّث الكل</button></div>"
             f"<p class=\"meta\">عدد أيام التحديث: {esc(days)} "
             f"(من المدة المختارة)</p></form>")
    if not selected:
        body += ("<p class=\"meta\">افتح فلتر العرض وعلّم على قناة "
                 "أو أكثر ودوس اعرض.</p>")
    for channel in selected:
        body += (f"<h2>{esc(channel.name)}</h2>"
                 + models_grid(models_by_channel.get(channel.id, []),
                               site_prices, csrf, back, show_prices=False,
                               form_id=f'models-form-{channel.id}',
                               empty_text="لا موديلات في المدة دي."))
    return page("المعاينة", body)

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

    def field(label, name, value="", password=False, placeholder=""):
        typ = "password" if password else "text"
        return (f"<div><label>{label}</label>"
                f"<input type=\"{typ}\" name=\"{name}\" dir=\"ltr\" "
                f"autocomplete=\"off\" value=\"{esc(value)}\" "
                f"placeholder=\"{esc(placeholder)}\"></div>")

    def secret(label, name, saved, placeholder):
        return field(label, name, password=True,
                     placeholder="محفوظ — اكتب جديد بس لو هتغيره"
                     if saved else placeholder)

    keys_open = " open" if ai_msg else ""
    return page("المزيد",
        f"<h2>المزيد</h2>"
        f"<h2>تحديث البرنامج</h2><p class=\"meta\">الإصدار الحالي {esc(VERSION)}. "
        f"التحديث من هنا على طول، وإعداداتك واتصالك بتيليجرام محفوظة.</p>"
        f"{('<p class=meta>' + esc(update_msg) + '</p>') if update_msg else ''}"
        f"<div class=\"row\">"
        f"<form method=\"post\" action=\"/update-check\" data-noajax=\"1\">"
        f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
        f"<button type=\"submit\">تحقق من تحديث</button></form>"
        f"<form method=\"post\" action=\"/update-apply\" data-noajax=\"1\">"
        f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
        f"<button type=\"submit\">حدّث دلوقتي</button></form></div>"
        f"<form method=\"post\" action=\"/settings\">"
        f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
        f"<details class=\"card-details\"{keys_open}><summary>مفاتيح الذكاء</summary>"
        f"<p class=\"meta\">المفتاح الواحد بيشتغل على النموذجين، وبيتحفظ على هاتفك بس.</p>"
        f"<div class=\"settings-grid\">"
        + secret("المفتاح", "gemini_key", settings.get("gemini_key"),
                 "حط المفتاح هنا")
        + field("النموذج الأضعف — الاسم والقسم", "light_model",
                settings.get("light_model", ""), placeholder="Gemini 3.5 Flash Lite")
        + field("النموذج الأقوى — المجمعة وصورة لكل لون", "strong_model",
                settings.get("strong_model", ""), placeholder="Gemini 3.8 Flash")
        + secret("مفتاح البديلة التانية — اختياري", "backup_key",
                 settings.get("backup_key"), "اختياري")
        + field("نموذج البديلة التانية — اختياري", "backup_model",
                settings.get("backup_model", ""))
        + field("معرف حساب كلاودفلير", "cf_account_id",
                settings.get("cf_account_id", ""))
        + secret("رمز وصول كلاودفلير", "cf_token",
                 settings.get("cf_token"), "حط الرمز هنا")
        + field("نموذج كلاودفلير", "cf_model",
                settings.get("cf_model", ""),
                placeholder="@cf/google/gemma-4-26b-a4b-it")
        + f"</div>"
        f"{''.join('<p class=meta>' + esc(line) + '</p>' for line in ai_msg or [])}"
        f"<div class=\"row\"><button class=\"secondary\" type=\"submit\" "
        f"formaction=\"/ai-test\">اختبر المفاتيح والنماذج</button></div></details>"
        f"<details class=\"card-details\"><summary>بيانات الموقع</summary>"
        f"<p class=meta>بيانات مدير الموقع للرفع، بتتحفظ على هاتفك بس وما بتظهرش.</p>"
        f"<div class=\"settings-grid\">"
        + field("بريد مدير الموقع", "site_admin_email",
                settings.get("site_admin_email", ""))
        + secret("كلمة سر مدير الموقع", "site_admin_password",
                 settings.get("site_admin_password"), "حط كلمة السر هنا")
        + f"</div></details>"
        f"<div class=\"row\"><button type=\"submit\">حفظ الإعدادات</button></div>"
        f"</form>"
        f"<h2>قواعدي المضافة</h2>{rule_rows}"
        f"<details class=\"card-details\"><summary>النصوص المتجاهلة</summary>"
        f"{ignored_rows}</details>")


def render_upload_status(items, site_prices, csrf):
    """حالة الرفع: اللي اتضغط رفعه يظهر هنا بحالته ولينك منتجه."""
    labels = {"uploading": "بيترفع…", "uploaded": "اترفع ✓",
              "failed": "وقع الرفع"}
    if not items:
        body = ("<h2>حالة الرفع</h2><p class=\"meta\">لا موديلات اترفعت "
                "أو بتترفع بعد — اعتمد من المراجعة ودوس ارفع على الموقع.</p>")
        return page("حالة الرفع", body)
    cards = ""
    for item in items:
        state = item.get("upload_state") or ""
        price = site_prices.get(item["key"]) or ""
        link = item.get("uploaded_link") or ""
        cards += (
            f"<div class=\"upload-card\" data-key=\"{esc(item['key'])}\">"
            f"<div><b>{esc(item.get('name') or item.get('code') or 'موديل')}</b>"
            f"<div class=\"meta\">{esc(item.get('code') or '')} "
            f"{esc(price)} جنيه</div>"
            f"<p class=\"bad upload-error\">{esc(item.get('upload_error') or '')}</p></div>"
            f"<span class=\"badge upload-badge state-{esc(state)}\">{labels.get(state, state)}</span>"
            f"<a class=\"upload-link\" href=\"{esc(link)}\" target=\"_blank\" "
            f"rel=\"noopener\" style=\"display:{'' if link else 'none'}\">افتح المنتج</a>"
            f"<form class=\"upload-retry\" method=\"post\" action=\"/review-upload\" "
            f"style=\"display:{'' if state == 'failed' else 'none'}\">"
            f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
            f"<input type=\"hidden\" name=\"key\" value=\"{esc(item['key'])}\">"
            f"<button type=\"submit\">أعد الرفع</button></form></div>")
    return page("حالة الرفع",
                f"<h2>حالة الرفع</h2><div id=\"upload-state\">{cards}</div>")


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


def _review_photo(item, photo, colours):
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
        photos_html = "".join(_review_photo(item, p, colours)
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
            f"<form method=\"post\" action=\"/review-approve\" class=\"rev-card\" data-key=\"{key}\">"
            f"<input type=\"hidden\" name=\"token\" value=\"{esc(csrf)}\">"
            f"<input type=\"hidden\" name=\"key\" value=\"{key}\">"
            f"<div class=\"rev-head\"><div class=\"rev-name-row\">"
            f"<p class=\"rev-name\">{esc(item.get('name') or 'الاسم لسه بيتحلل')}</p>"
            f"<details><summary class=\"btn secondary\">عدّل البيانات</summary>"
            f"<label>الاسم</label><input name=\"name\" value=\"{esc(item.get('name') or '')}\">"
            f"<label>الكود</label><input name=\"code\" value=\"{esc(item.get('code') or '')}\">"
            f"<label>سعر الموقع</label><input type=\"number\" name=\"site_price\" "
            f"value=\"{esc(price)}\">{size_btns}"
            f"<label>مقاسات/أبعاد مكتوبة</label><input name=\"sizes_text\" "
            f"value=\"{esc('، '.join(str(x) for x in sizes))}\">"
            f"<div class=\"row\"><button class=\"secondary\" type=\"submit\" "
            f"formaction=\"/review-data\">حفظ البيانات</button></div></details></div>"
            f"<div class=\"rev-side\">"
            f"<details><summary class=\"btn delete-model\">احذف الموديل</summary>"
            f"<p class=meta>هيتشال من المراجعة والاختيارات خالص.</p>"
            f"<button class=danger type=submit formaction=/review-remove>"
            f"تأكيد حذف الموديل</button></details>"
            f"<details><summary class=\"btn secondary\">وصف التاجر</summary>"
            f"<pre>{esc(item.get('caption') or '')}</pre></details></div></div>"
            f"<div class=\"rev-pills\">"
            + (f"<span class=\"pill blue\">{esc(item['code'])}</span>"
               if item.get("code") else "")
            + sizes_pill
            + f"<span class=\"pill red\">{esc(price)} جنيه</span>"
              f"<span class=\"meta\">{esc(status)}</span></div>"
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
            + (f"<p class=\"bad\">{esc('؛ '.join(probs))}</p>" if probs else "")
            + (f"<p><a class=\"upload-link\" href=\"{esc(item['uploaded_link'])}\" "
               f"target=_blank rel=noopener>افتح المنتج على الموقع</a></p>"
               if item.get("uploaded_link") else
               f"<div class=row><button type=submit "
               f"formaction=/review-upload>ارفع على الموقع</button></div>"
               if item.get("approved") else "")
            + f"<div class=\"approve-bar\"><button type=\"submit\">"
              f"{'معتمد ✓' if item.get('approved') else 'اعتمد الموديل'}</button></div>"
              f"</form>")
    return page("المراجعة", "".join(parts))
