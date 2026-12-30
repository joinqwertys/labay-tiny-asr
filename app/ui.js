// Оформление и движение: бегущая подложка переключателей, плеер с волной, окно подтверждения, «О программе».
// Помощники $, fmt, api лежат в index.html и нужны только во время работы.
const ic=n=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg'),u=document.createElementNS(s.namespaceURI,'use');u.setAttribute('href','#i-'+n);s.append(u);return s};
const el=(t,c,p={})=>Object.assign(document.createElement(t),{className:c},p);

/* ---------- движение ---------- */
// full - всегда плавно, auto - как в Windows (prefers-reduced-motion), less - без движения. По умолчанию плавно: так решил владелец
const calm=matchMedia('(prefers-reduced-motion:reduce)');
const moving=()=>{const m=localStorage.motion||'full';return m=='full'||m=='auto'&&!calm.matches};
const motion=()=>document.documentElement.dataset.motion=moving()?'full':'less';motion();calm.onchange=motion;
// мягкое появление нового содержимого; повторный вызов прерывает прежний
const appear=(e,y=6)=>{e.getAnimations().forEach(a=>a.id=='in'&&a.cancel());if(moving())e.animate([{opacity:0,transform:`translateY(${y}px)`},{opacity:1,transform:'none'}],{duration:320,easing:'cubic-bezier(.2,.6,.25,1)',id:'in'})};

/* ---------- переключатели ---------- */
// подложка едет за выбранным пунктом: здесь только измеряем, движение задано в style.css
const ON='[aria-selected=true],[aria-pressed=true],[aria-current]:not([aria-current=false]),label:has(:checked)';
function slide(s){const a=s.querySelector(ON),w=s.clientWidth;if(!w||!a)return void(s.style.setProperty('--o',0),delete s.dataset.live);
 // первое место и смена ширины окна - без движения
 if(s.w_!=w){delete s.dataset.live;s.w_=w}
 for(const [k,v] of [['x',a.offsetLeft],['y',a.offsetTop],['w',a.offsetWidth],['h',a.offsetHeight]])s.style.setProperty('--'+k,v+'px');s.style.setProperty('--o',1);
 if(!s.dataset.live){s.offsetWidth;s.dataset.live=1}}
const segSize=new ResizeObserver(l=>l.forEach(x=>slide(x.target.closest('.seg'))));
function seg(s){segSize.observe(s);for(const x of s.children)segSize.observe(x);s.addEventListener('change',()=>slide(s));
 new MutationObserver(m=>{for(const x of m)for(const n of x.addedNodes)if(n.nodeType==1)segSize.observe(n);slide(s)}).observe(s,{subtree:true,childList:true,attributes:true,attributeFilter:['aria-selected','aria-pressed','aria-current']});slide(s)}
// набор радиокнопок, который снаружи ведёт себя как select: value, options, focus, onchange
function choice(f,items){f.replaceChildren(...items.map(([v,t,title])=>{const l=el('label','',{title:title||''}),i=el('input','',{type:'radio',name:f.id+'_',value:v});if(title)i.setAttribute('aria-label',title);l.append(i,el('span','',{textContent:t}));return l}));
 const all=()=>[...f.querySelectorAll('input')];
 Object.defineProperties(f,{value:{configurable:true,get:()=>all().find(i=>i.checked)?.value||'',set:v=>{for(const i of all())i.checked=i.value==String(v);slide(f)}},options:{configurable:true,get:()=>all().map(i=>({value:i.value,set textContent(t){i.nextSibling.textContent=t}}))}});
 f.focus=()=>(all().find(i=>i.checked)||all()[0])?.focus()}

/* ---------- кнопки и окна ---------- */
// подпись кнопки: рядом может стоять значок, его не трогаем
const lab=b=>b.querySelector('span')||b;
const flash=(b,k,done='copied')=>{const s=lab(b);s.textContent=T(done);clearTimeout(b.t_);b.t_=setTimeout(()=>s.textContent=T(k),1500)};
function sure(text,yes){const d=$('sd');$('sdm').textContent=text;$('sdy').textContent=T(yes);$('sdy').className=yes=='yes_del'?'red':'pri';d.returnValue='';d.showModal();
 return new Promise(r=>d.addEventListener('close',()=>r(!!d.returnValue),{once:true}))}

/* ---------- плеер ---------- */
const RATES=[1,1.25,1.5,2,.75];
// a - обычный <audio> без своих кнопок; всё остальное в программе работает с ним как раньше
function player(a){
 const NS='http://www.w3.org/2000/svg',p=el('div','player'),b=el('button','pri icon',{type:'button'}),w=el('div','wave'),t=el('time',''),r=el('input','',{type:'range',min:0,max:1,step:.1,value:0}),v=el('button','quiet icon',{type:'button'}),vr=el('input','vol',{type:'range',min:0,max:1,step:.05,value:1}),s=el('button','quiet rate',{type:'button',textContent:'1×',title:T('speed')}),d=el('a','btn quiet icon',{title:T('dl_a'),download:''}),x=el('div','pl');
 let peaks=[],raf=0,held=false;
 const len=()=>isFinite(a.duration)&&a.duration||0,name=(e,k)=>{e.title=T(k);e.setAttribute('aria-label',T(k))};
 const line=[0,1].map(()=>{const g=document.createElementNS(NS,'svg'),q=document.createElementNS(NS,'path');g.setAttribute('preserveAspectRatio','none');g.setAttribute('aria-hidden','true');q.setAttribute('vector-effect','non-scaling-stroke');g.append(q);return g});
 // настоящая громкость записи с сервера; пока её нет - ровная линия
 const draw=()=>{const n=Math.max(12,Math.floor(w.clientWidth/6.5)),k=peaks.length;let o='';for(let i=0;i<n;i++){let m=0;for(let j=Math.floor(i*k/n);j<Math.max(Math.floor((i+1)*k/n),Math.floor(i*k/n)+1)&&j<k;j++)m=Math.max(m,peaks[j]);const h=5+m*40;o+=`M${i+.5} ${50-h}V${50+h}`}
  for(const g of line){g.setAttribute('viewBox',`0 0 ${n} 100`);g.firstChild.setAttribute('d',o)}};
 const paint=()=>{const c=a.currentTime,l=len();w.style.setProperty('--p',l?c/l*100+'%':'0%');if(!held)r.value=c;const q=fmt(c)+' / '+fmt(l);if(t.textContent!=q){t.textContent=q;r.setAttribute('aria-valuetext',q)}};
 const loop=()=>{paint();raf=a.paused?0:requestAnimationFrame(loop)};
 const state=()=>{b.replaceChildren(ic(a.paused?'play':'pause'));name(b,a.paused?'play':'pause');if(!a.paused&&!raf)loop()};
 const loud=()=>{const m=a.muted||!a.volume;v.replaceChildren(ic(m?'mute':'vol'));name(v,m?'unmute':'mute');vr.value=m?0:a.volume;vr.style.setProperty('--v',vr.value*100+'%')};
 const toggle=()=>a.paused?a.play().catch(()=>{}):a.pause();
 a.addEventListener('loadstart',()=>{peaks=[];draw();paint();const u=a.getAttribute('src');if(u)d.href=u});
 a.addEventListener('loadedmetadata',async()=>{r.max=len()||1;paint();const u=a.getAttribute('src');if(!u?.startsWith('/api/archive/'))return;try{const l=await api(u.replace('/audio','/peaks'));if(a.getAttribute('src')==u){peaks=l;draw();appear(w,0)}}catch{}});
 for(const e of ['timeupdate','seeked','durationchange'])a.addEventListener(e,()=>{r.max=len()||1;paint()});
 for(const e of ['play','pause','ended','emptied'])a.addEventListener(e,state);a.addEventListener('volumechange',loud);
 b.onclick=toggle;v.onclick=()=>{if(!a.volume)a.volume=1,a.muted=false;else a.muted=!a.muted};vr.oninput=()=>{a.volume=+vr.value;a.muted=false};
 r.oninput=()=>{a.currentTime=+r.value;paint()};r.onpointerdown=()=>held=true;r.onpointerup=r.onpointercancel=()=>held=false;
 r.onkeydown=e=>{const k={ArrowLeft:-5,ArrowRight:5,ArrowDown:-5,ArrowUp:5}[e.key];if(k){e.preventDefault();a.currentTime=Math.max(0,Math.min(len(),a.currentTime+k));paint()}else if(e.key==' '){e.preventDefault();toggle()}};
 s.setAttribute('aria-label',T('speed'));s.onclick=()=>{const n=RATES[(RATES.indexOf(a.playbackRate)+1)%RATES.length];a.defaultPlaybackRate=a.playbackRate=n;s.textContent=n.toLocaleString(ui)+'×'};
 r.setAttribute('aria-label',T('pos'));vr.setAttribute('aria-label',T('volume'));d.setAttribute('aria-label',T('dl_a'));d.append(ic('save'));w.append(...line,r);x.append(v,vr,s,d);
 a.replaceWith(p);p.append(a,b,w,t,x);new ResizeObserver(draw).observe(w);state();loud();paint();return p}

// живая волна во время записи: столбики двигает громкость микрофона
const levels=(()=>{const h=Array(56).fill(0);return v=>{const e=$('lv');if(!e.firstChild)e.append(...h.map(()=>el('i','')));if(v==null)h.fill(0);else{h.push(v);h.shift()}[...e.children].forEach((x,i)=>x.style.transform=`scaleY(${Math.max(.05,h[i])})`)}})();

/* ---------- версии и «О программе» ---------- */
let vers={models:{},libs:[]},asked=false;
// что записал автор модели, ревизия его весов и отпечаток нашего файла - три разные вещи, подсказка говорит, где что
function ver(k){const m=vers.models[k],e=el('span','ver');e.dataset.m=k;if(!m)return e;
 e.append(el('span','',{textContent:m.v||T('ver_no'),title:T(m.v?'ver_t':'ver_no_t')}));const s=el('small',''),add=(t,k)=>{if(s.firstChild)s.append(' · ');s.append(el('span','',{textContent:t,title:T(k)}))};
 if(m.rev)add(T('ver_rev',m.rev),'ver_rev_t');else if(m.sha)add(T('ver_sha',m.sha),'ver_sha_t');if(m.fmt)add(m.fmt,'ver_fmt_t');if(s.firstChild)e.append(s);return e}
async function versions(){if(asked)return;asked=true;try{vers=await api('/api/versions')}catch{asked=false;return}
 document.querySelectorAll('.ver[data-m]').forEach(e=>e.replaceWith(ver(e.dataset.m)));$('appv').textContent=T('a_ver',vers.app);
 $('libs').replaceChildren(...vers.libs.map(([n,v])=>{const s=el('span','note',{textContent:n+' '});s.append(el('b','',{textContent:v}));return s}))}
const REPO='https://github.com/joinqwertys/labay-tiny-asr';
const LINKS=[['branch','l_repo',REPO],['branch','l_me','https://github.com/joinqwertys'],['card','l_in','https://www.linkedin.com/in/ihor-baibuzenko-b5956712a/']]; // пустая строка вместо адреса покажет «Ссылка не указана»
function about(){$('gh').href=REPO;
 $('links').replaceChildren(...LINKS.map(([i,k,u])=>{const a=el(u?'a':'button','btn',u?{href:u,target:'_blank',rel:'noreferrer'}:{disabled:true}),s=el('span','',{textContent:T(k)});s.append(el('small','',{textContent:u?u.replace(/^https:\/\/(www\.)?|\/$/g,''):T('l_none')}));a.append(ic(i),s);return a}));
 $('log').replaceChildren(...LOG.map(([v,d,...t])=>{const r=el('div','rel_'),h=el('div',''),l=el('ul','');h.append(el('h3','',{textContent:v}),el('span','note',{textContent:new Date(d+'T12:00').toLocaleDateString(ui=='en'?'en-GB':ui,{day:'numeric',month:'long',year:'numeric'})}));l.append(...t[UI.indexOf(ui)].map(x=>el('li','',{textContent:x})));r.append(h,l);return r}))}
function uiInit(){player($('au'));document.querySelectorAll('.seg').forEach(seg);about();
 for(const i of $('mo').querySelectorAll('input')){i.checked=i.value==(localStorage.motion||'full');i.onchange=()=>{localStorage.motion=i.value;motion()}}slide($('mo'))}
