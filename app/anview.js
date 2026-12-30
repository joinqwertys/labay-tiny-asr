// Вкладка «Анализ речи»: показывает то, что посчитал analysis.js. Общие помощники ($, el, ic, seek, nm, api, save) лежат в index.html.
// Какая методика стоит за каждым блоком; показывается под «Как посчитано»
const METHOD={key:'TextRank: Mihalcea, Tarau, 2004',topics:'TextTiling: Hearst, 1997 · TF-IDF: Spärck Jones, 1972',near:'TF-IDF, cosine similarity: Salton, Buckley, 1988',phrases:'n-grams: Shannon, 1948',
 change:'Repair organization: Schegloff, Jefferson, Sacks, 1977',cond:'Dictionary content analysis: Stone et al., 1966',deals:'Speech acts: Austin, 1962; Searle, 1969, 1976',ask:'Adjacency pairs: Schegloff, Sacks, 1973',
 people:'Participation: Bales, 1950 · Turn-taking: Sacks, Schegloff, Jefferson, 1974 · MATTR: Covington, McFall, 2010',next:'Lag-sequential analysis: Bakeman, Gottman, 1997',pauses:'Turn-taking: Sacks, Schegloff, Jefferson, 1974',
 pairs:'Collocations: Church, Hanks, 1990',words:'Frequency profile: Zipf, 1949',kwic:'KWIC: Luhn, 1960',facts:'Entity extraction: Nadeau, Sekine, 2007',tags:'Content analysis: Berelson, 1952; Krippendorff, 1980 · Framework: Ritchie, Spencer, 1994',args:'Argument model: Toulmin, 1958',terms:'Dictionary content analysis: Stone et al., 1966',fill:'Dictionary content analysis: Stone et al., 1966',cmpw:'Log-likelihood G²: Dunning, 1993',same:'TF-IDF, cosine similarity: Salton, Buckley, 1988',cmpf:'Entity extraction: Nadeau, Sekine, 2007'};
const TABS=['over','topics','deals','people','words','cmp'],DEALS=['agree','promise','task','propose','refuse','change','ask','need'];
let an=null,at_='text',past=[],scrolls={},panelBack=null;
const F0={k:null,lang:null,from:0,to:Infinity},A={tab:'over',...F0,forms:true,stop:false,exact:false,cs:false,neg:false,pick:null,q:'',only:'',todo:false,more:{},ctx:2,u:null};
const own=()=>job.analysis.data,rkey=u=>u.g+'-'+u.h,rev=u=>own().review?.[rkey(u)]||{},kindOf=u=>{const r=rev(u),k=r.kind||u.kind;return r.s=='no'||k=='none'?null:k};
const kindT=k=>T('k_'+k),ttype=()=>own().type||(used().length<2?'speech':'meeting');

/* ---------- хранение отметок ---------- */
let saving=Promise.resolve();
function keepAn(fn,back){const d=own();if(!back){past.push(JSON.stringify(d));if(past.length>50)past.shift()}fn(d);const j=job,g=j.gen||0,body=JSON.stringify(d);
 $('ans').className='note';$('ans').textContent=T('saving');
 saving=saving.then(async()=>{if(g!=(j.gen||0))return;try{const r=await fetch(`/api/archive/${j.id}/analysis`,{method:'PUT',headers:{'Content-Type':'application/json'},body:`{"rev":${j.analysis.rev},"data":${body}}`}),x=await r.json();
  if(r.status==409){j.gen=g+1;const n=await api('/api/jobs/'+j.id);j.analysis=n.analysis;if(job==j){past=[];anDraw();$('ans').className='err';$('ans').textContent=T('an_conflict')}return}
  if(!r.ok)throw Error(T(x.detail));j.analysis.rev=x.rev;if(job==j)$('ans').textContent=T('saved')}
 catch(e){if(job==j){$('ans').className='err';$('ans').textContent=T('e_save',e instanceof TypeError?T('off'):e.message)}}});anDraw()}
const review=(u,x)=>keepAn(d=>{const r={...rev(u),...x};for(const k in r)if(!r[k])delete r[k];d.review??={};Object.keys(r).length?d.review[rkey(u)]=r:delete d.review[rkey(u)]});

/* ---------- расчёт ---------- */
const filt=()=>A.k!=null||A.lang!=null||A.from>0||A.to<Infinity;
const inU=(u,g)=>u.g<=g&&g<u.h;
function calc(){an??={};if(!an.D)setWords(localStorage.syn||'',localStorage.hide||'');const D=an.D??=anDoc(job.turns,view,langs(job)),ap=own().apart||[],jn=own().join||[],key=JSON.stringify([ap,jn]);if(an.key!=key){an.key=key;an.L=an.id=null;D.apart=(u,v)=>ap.some(([p,q])=>inU(u,p)&&inU(v,q)||inU(u,q)&&inU(v,p))}an.L??=links(D);const id=[A.k,A.from,A.to,A.lang].join();if(an.id==id)return an.R;
 const S=anSub(D,A),B=anSub(D,{from:A.from,to:A.to,lang:A.lang}),ls=links(S),ph=phrases(S);an.id=id;
 return an.R={S,B,P:voicesOf(B),mine:voicesOf(S),ph,rep:repeated(S,ph),near:regroup(S,near(S,ls),jn),key:keyUnits(S,ls),changes:numChanges(D,an.L).filter(x=>S.U.includes(x.to)),facts:factList(S)}}
const todo_=u=>!!kindOf(u)&&!['ok','no'].includes(rev(u).s);
const tops=()=>{const t=topics(an.D,own().cuts);t.forEach((x,i)=>{const n=x.top.slice(0,3).join(', ');x.i=i;x.name=own().tnames?.[x.g]||(n?n[0].toUpperCase()+n.slice(1):T('t_n',i+1))});return t};
const inKind=(R,k)=>R.S.U.filter(u=>kindOf(u)==k);
const pick_=(R,...t)=>R.S.U.filter(u=>rev(u).s!='no'&&t.some(x=>u.tags.includes(x)||kindOf(u)==x));

/* ---------- кирпичики ---------- */
const btn=(t,f,c='',{i,...p}={})=>{const b=el('button',c,{type:'button',textContent:t,onclick:f,...p});if(i)b.prepend(ic(i));return b};
const play=s=>{if(!job.audio)return '';const b=el('button','icon quiet',{type:'button',title:T('hear'),onclick:()=>seek(Math.max(0,s-.2))});b.setAttribute('aria-label',T('hear')+' '+fmt(s));b.append(ic('play'));return b};
const num=(x,d=0)=>x==null?T('an_few'):x.toLocaleString(ui,{maximumFractionDigits:d}),pct=x=>num(x,1)+'%';
const who_=k=>{const s=el('b','anw',{textContent:nm(k)});s.style.color=col(k);return s};
function quote(u,a,b,hit=u.hit,W=an.D.W){const p=el('span','');for(let n=a??u.a;n<=(b??u.b-1);n++){const w=W[n];if(n>(a??u.a)&&!w.j)p.append(' ');p.append(hit?.has(n)?el('mark','',{textContent:w.x}):w.x)}return p}
// метод и авторы видны сразу; нажатие открывает справку на заголовке, где есть название метода (до запятой или двоеточия)
const LITE=['change','deals','ask','args','next','facts','cmpf'];
const meth=k=>METHOD[k]?btn(METHOD[k]+(LITE.includes(k)?' · '+T('m_lite'):''),()=>showHelp(METHOD[k].match(/^[^:,]+/)[0]),'lnk',{title:T('m_about')}):el('span','',{textContent:T('m_plain')});
const how=k=>{const w=el('div','how'),d=el('details','');w.dataset.h=k;d.append(el('summary','',{textContent:T('how')}),el('p','',{textContent:T('h_'+k)}));w.append(meth(k),d);return w};
// блок: заголовок, число, пояснение, первые n строк и «Показать все»
function block(id,title,items,row,{n=5,none='an_none',h=id,extra}={}){if(A.todo)items=items.filter(x=>!x?.tags||todo_(x));const s=el('section','ab'),x=el('h3','',{textContent:title});if(items.length)x.append(el('span','note',{textContent:' '+items.length}));s.append(x,how(h));if(extra)s.append(extra);
 if(!items.length){s.append(el('p','note',{textContent:T(none)}));return s}
 const l=el('ul','anl'),all=A.more[id];for(const i of all?items:items.slice(0,n)){const li=el('li','');li.append(...[row(i)].flat());l.append(li)}s.append(l);
 if(items.length>n)s.append(btn(all?T('less'):T('all',items.length),()=>{A.more[id]=!all;anDraw()},'quiet'));return s}
const state=u=>{const r=rev(u);return r.s=='later'?T('st_later'):r.s=='ok'?T('st_ok'):r.s=='no'?T('st_no'):r.kind||r.note?T('st_fix'):u.kind?T('st_rule'):T('st_quote')};
function card(u,note,hit){const b=el('button','anc'+(A.u==u?' on':''),{type:'button',onclick:()=>openUnit(u)}),k=kindOf(u),m=el('span','note');b.dataset.u=u.i;b.append(quote(u,null,null,hit||u.hit));
 if(job.speakers>1)m.append(who_(u.k),' · ');m.append([fmt(u.s),k&&kindT(k),...u.tags.filter(t=>['cond','doubt','said','done','ban','fore'].includes(t)).map(kindT),state(u)].filter(Boolean).join(' · '));b.append(m);
 if(rev(u).note)b.append(el('span','',{textContent:T('e_note')+': '+rev(u).note}));if(note)b.append(note);return [b,play(u.s)]}
const lead=(t,u)=>{const s=el('span','note rel');s.append(t+' ');if(u)s.append((job.speakers>1?nm(u.k)+', ':'')+fmt(u.s)+': '+(u.text.length>140?u.text.slice(0,140)+'…':u.text));return s};
const askNote=u=>{const r=replies(an.D,u,used().length<2);return r.length?lead(T('a_next'),r[0]):lead(T('a_no'))};
const chgNote=u=>{const e=earlier(an.D,an.L,u);return e?lead(T('c_maybe'),e):null};
const noteOf=u=>kindOf(u)=='ask'?askNote(u):u.tags.includes('change')||u.tags.includes('again')?chgNote(u):null;
const row=u=>card(u,noteOf(u));
// строка со списком мест: слово, фраза, число
const spots=(label,at,note,big)=>{const b=el('button','anc',{type:'button',onclick:()=>openList(label,at)});b.append(el('span','',{textContent:label}),el('span','note',{textContent:note}));if(big)b.append(big);return b};
const spark=(bins)=>{const m=Math.max(...bins.map(x=>x||0))||1,s=el('span','spark');s.setAttribute('aria-hidden','true');for(const x of bins){const i=el('i','');i.style.height=Math.max(6,(x||0)/m*100)+'%';if(!x)i.className='z';s.append(i)}return s};

/* ---------- разделы ---------- */
const V={
 over(R){const o=[],U=R.S.U,p=R.mine,n=p.words,one=used().length<2,ty=ttype(),sec=p.talk.total;
  const m=el('dl','nums');for(const [t,v] of [[T('n_len'),filt()?fmt(sec):fmt(job.duration)],[T('n_words'),num(n)],[T('n_rate'),sec>=10?num(n/sec*60):T('an_few')],[T('n_rep'),pct(n?R.rep/n*100:0)],[T('n_ask'),num(inKind(R,'ask').length)]]){const d=el('div','');d.append(el('dt','note',{textContent:t}),el('dd','',{textContent:v}));m.append(d)}
  o.push(m,how('over'),line(R));
  const B={key:()=>block('key',T('b_key'),R.key,u=>card(u)),
   change:()=>block('change',T('b_change'),[...new Set([...pick_(R,'change','refuse'),...R.changes.map(x=>x.to)])].sort((a,b)=>a.i-b.i),row,{none:'n_change'}),cond:()=>block('cond',T('b_cond'),pick_(R,'cond'),row),
   deals:()=>block('dealsum',T('b_deals'),R.S.U.filter(u=>['agree','promise','task'].includes(kindOf(u))),row,{h:'deals',none:'n_deals'}),
   ask:()=>block('ask',T('b_ask'),inKind(R,'ask').sort((a,b)=>replies(an.D,a,one).length-replies(an.D,b,one).length),row,{none:'n_ask0'}),
   rep:()=>repeats(R),args:()=>args(R)};
  for(const k of {speech:['key','rep','args','change','cond'],interview:['ask','key','change','cond'],meeting:['change','deals','ask','cond','key']}[ty])if(k!='deals'||ty!='speech')o.push(B[k]());return o},
 topics(R){const t=tops().filter(x=>x.e>=A.from&&x.s<A.to),o=[];
  const x=el('div','row');if(own().cuts)x.append(btn(T('t_auto'),()=>keepAn(d=>{delete d.cuts}),'quiet'));
  o.push(block('topics',T('b_topics'),t,s=>{const w=el('div','top'),i=el('input','',{value:s.name,maxLength:120,onchange:()=>keepAn(d=>{d.tnames??={};i.value.trim()?d.tnames[s.g]=i.value.trim():delete d.tnames[s.g]})}),r=el('div','row');i.setAttribute('aria-label',T('t_name'));
   r.append(btn(fmt(s.s)+'–'+fmt(s.e),()=>job.audio&&seek(s.s),'quiet'),btn(T('t_only'),()=>{A.from=s.s;A.to=an.D.U[s.b]?.s??Infinity;anDraw()},'quiet'));if(s.i)r.append(btn(T('t_join'),()=>keepAn(d=>{d.cuts=tops().slice(1).map(z=>z.g).filter(g=>g!=s.g)}),'quiet'));
   if(used().length>1)for(const k of used()){const z=an.D.U.slice(s.a,s.b).filter(u=>u.k==k&&R.S.U.includes(u));if(z.length)r.append(btn(nm(k)+' '+z.length,()=>openList(s.name+' · '+nm(k),z.map(u=>({u}))),'quiet'))}
   w.append(i,el('span','note',{textContent:[N(s.words,'w'),s.top.join(', ')].filter(Boolean).join(' · ')}),r);return w},{n:20,extra:x}),tagBlock(R),repeats(R),args(R));return o},
 deals(R){const o=[],c=el('div','row chipsel'),all=DEALS.map(k=>[k,inKind(R,k)]),no=R.S.U.filter(u=>rev(u).s=='no');
  const chip=(v,t)=>{const b=btn(t,()=>{A.only=v;anDraw()});b.setAttribute('aria-pressed',A.only==v);return b};c.append(chip('',T('d_all')),...all.filter(x=>x[1].length).map(([k,u])=>chip(k,kindT(k)+' '+u.length)));if(no.length)c.append(chip('no',T('st_no')+' '+no.length));
  o.push(el('p','note',{textContent:T('d_n')}),c);
  if(A.only=='no')o.push(block('no',T('st_no'),no,row,{n:50,h:'deals'}));else{let any=false;for(const [k,u] of all){const x=A.todo?u.filter(todo_):u;if((!A.only||A.only==k)&&x.length){any=true;o.push(block('d_'+k,kindT(k),x,row,{n:A.only?50:5,h:k=='ask'?'ask':k=='change'?'change':'deals'}))}}if(!any)o.push(el('p','note',{textContent:T('n_deals')}))}return o},
 people(R){const P=R.P,one=P.list.length<2,o=[],w=el('div','tb'),t=el('table',''),cols=[['p_who_',p=>{const b=btn(nm(p.k),()=>{A.k=A.k==p.k?null:p.k;anDraw()},'who');b.style.setProperty('--c',col(p.k));b.title=T('p_only');return b}],['n_words',p=>num(p.words)],...(one?[]:[['p_share',p=>pct(p.share)]]),['p_time',p=>fmt(p.sec)],...(one?[]:[['p_tshare',p=>pct(p.time)]]),['n_rate',p=>num(p.rate)],['p_turns',p=>num(p.turns)],['p_med',p=>num(p.med,1)],['p_long',p=>{const b=btn(N(p.long.w,'w'),()=>openUnit(p.long.u),'quiet');return b}],['n_ask',p=>num(p.asks)],['p_div',p=>p.mattr==null?T('an_few'):num(p.mattr,2)]];
  const h=el('tr','');h.append(...cols.map(([k])=>{const x=el('th','',{textContent:T(k)});x.scope='col';return x}));t.append(h);for(const p of P.list){const r=el('tr',A.k==p.k?'on':'');r.append(...cols.map(([,f])=>{const d=el('td','');d.append(f(p));return d}));t.append(r)}w.append(t);
  const s=el('section','ab');s.append(el('h3','',{textContent:T('b_people')}),how('people'),w);o.push(s);
  if(!one){const over=job.turns.reduce((n,x)=>n+(x.over?.length||0),0);s.append(el('p','note',{textContent:(P.talk.over>0?T('p_over',fmt(P.talk.over)):T('p_over0'))+(over?' '+T('p_marks',over):'')}));
   o.push(block('next',T('b_next'),P.next,x=>spots(nm(x.a)+' → '+nm(x.b),x.at.map(u=>({u})),N(x.n,'time')),{n:8}))}
  o.push(block('pauses',T('b_pauses'),[...P.pauses].sort((a,b)=>b[1]-b[0]-a[1]+a[0]),([a,b])=>[el('span','anp0',{textContent:fmt(a)+' · '+T('sec',num(b-a,1))}),play(Math.max(0,a-2))],{none:'n_pauses'}));
  const m=an.D.U.length&&own().tags?.length?tagBlock(R):null;if(m&&!one)o.push(m);return o},
 words(R){const o=[],f=el('form','row',{onsubmit:e=>{e.preventDefault();A.q=q.value.trim();if(A.q)find_()}}),q=el('input','',{type:'search',value:A.q,placeholder:T('w_ph')});q.setAttribute('aria-label',T('w_ph'));
  const ck=(k,t,g)=>{const l=el('label','ck'),i=el('input','',{type:'checkbox',role:'switch',checked:A[k],onchange:()=>{A[k]=i.checked;g?g():anDraw()}});l.append(i,T(t));return l},find_=()=>openList('«'+A.q+'»',kwic(R.S,A.q,{forms:!A.exact,cs:A.cs,neg:A.neg}));f.append(q,btn(T('w_find'),null,'pri',{type:'submit',i:'find'}));
  const s=el('section','ab');s.append(el('h3','',{textContent:T('b_kwic')}),how('kwic'),f);const r1=el('div','row');r1.append(ck('exact','w_exact',()=>{}),ck('cs','w_case',()=>{}),ck('neg','w_neg',()=>{}));s.append(r1);const sd=el('details','bulk'),sf=el('div','tagf');for(const k of ['syn','hide']){const l=el('label',''),i=el('input','',{value:localStorage[k]||'',placeholder:T('w_'+k+'_ph'),onchange:()=>{localStorage[k]=i.value;anStale()}});l.append(el('span','note',{textContent:T('w_'+k)}),i);sf.append(l)}sd.append(el('summary','',{textContent:T('w_own')}),sf);s.append(sd);o.push(s);
  const W=words(R.S,A),r2=el('div','row');r2.append(ck('forms','w_forms'),ck('stop','w_stop'));
  o.push(block('words',T('b_words'),W.list.slice(0,300),x=>spots(x.word+(x.f.length>1?' ('+x.f.slice(1,4).join(', ')+(x.f.length>4?'…':'')+')':''),x.at.map(a=>({u:unitAt(a),a,b:a})),[N(x.n,'time'),T('w_per',num(x.per,1)),T('w_first',fmt(an.D.W[x.at[0]].s))].join(' · '),spark(x.rate)),{n:15,extra:r2}),
   block('pairs',T('b_pairs'),pairs(R.S),x=>spots(x.word,x.at,N(x.at.length,'time')),{n:10}),block('phr2',T('b_phr2'),R.ph.filter(p=>p.n<4),phr,{n:10,h:'phrases'}));
  for(const [ty,list] of Map.groupBy(R.facts,x=>x.type=='num'&&!x.unit?'bare':x.type).entries().toArray().sort((a,b)=>FT.indexOf(a[0])-FT.indexOf(b[0])))o.push(block('f_'+ty,T('f_'+ty),list.sort((a,b)=>b.at.length-a.at.length||a.a-b.a),factRow,{n:8,h:'facts'}));
  const tl=countList(R.S,terms);if(terms.length)o.push(block('terms',T('b_terms'),tl,x=>spots(x.q,x.at,N(x.at.length,'time'))));
  const list=localStorage.fill??[...new Set(langs(job).map(l=>FILL[l.split('-')[0]]).filter(Boolean))].join(', '),ta=el('input','',{value:list,onchange:()=>{localStorage.fill=ta.value;anDraw()}});ta.setAttribute('aria-label',T('fl_l'));
  o.push(block('fill',T('b_fill'),countList(R.S,list.split(',').map(x=>x.trim()).filter(Boolean),false),x=>spots(x.q,x.at,[N(x.at.length,'time'),T('w_per',num(x.at.length/W.total*1000,1))].join(' · ')),{n:12,extra:ta}));return o},
 // сравнение: другая запись из архива или остальная часть этой же
 cmp(R){const s=el('section','ab'),q=el('select','',{onchange:async()=>{A.cmp=q.value;an.other=null;if(A.cmp&&A.cmp!='rest'){const id=job.id,a=an;try{const j=await api('/api/jobs/'+A.cmp);if(job?.id!=id||an!=a)return;a.other={j,D:anDoc(j.turns,seen(j.turns),langs(j))}}catch(e){A.cmp='';$('ans').className='err';$('ans').textContent=e instanceof TypeError?T('off'):e.message}}anDraw()}});
  q.setAttribute('aria-label',T('m_with'));q.add(new Option(T('choose'),''));if(filt())q.add(new Option(T('m_rest'),'rest'));for(const m of A.list||[])if(m.id!=job.id)q.add(new Option(m.title+' · '+when(m.created),m.id));q.value=A.cmp;if(!q.value)A.cmp='';
  if(!A.list)api('/api/archive').then(l=>{A.list=l.filter(m=>!m.stage);if(A.tab=='cmp')anDraw()}).catch(()=>{});s.append(el('h3','',{textContent:T('m_with')}),el('p','note',{textContent:T('m_n')}),q);const C=cmpData(R);if(!C)return [s];
  const {j,Y}=C.o,name=k=>j==job?nm(k):j.names[k]?.trim()||T('speaker',k+1),far=(u,hit=new Set())=>{const a=el('a','anc',{href:'#'+j.id,onclick:e=>{if(j==job){e.preventDefault();openUnit(u)}}});a.append(el('span','note',{textContent:(j==job?T('m_rest'):j.title)+' · '+name(u.k)+' · '+fmt(u.s)}),quote(u,null,null,hit,Y.W));return a};
  const w=x=>spots(x.word,kwic(R.S,x.word,{forms:true}),T('m_per',num(x.pa,1),num(x.pb,1)));
  return [s,block('same',T('m_same'),C.same,x=>{const d=el('div','top');d.append(...card(x.a,x.diff.length?lead(x.diff.map(d=>T('df_'+d)).join(' · ')):null,only(an.D,x.a,Y,x.b)).slice(0,1),far(x.b,only(Y,x.b,an.D,x.a)));return d},{n:8}),
   block('m_add',T('m_add'),C.added,factRow,{n:8,h:'cmpf'}),block('m_gone',T('m_gone'),C.gone,x=>{const d=el('div','top');d.append(el('b','',{textContent:x.said}),far(x.u));return d},{n:8,h:'cmpf'}),
   block('m_mine',T('m_mine'),C.mine,w,{n:10,h:'cmpw'}),block('m_other',T('m_other'),C.other,x=>el('span','anp0',{textContent:x.word+' · '+T('m_per',num(x.pa,1),num(x.pb,1))}),{n:10,h:'cmpw'})]}};
function cmpData(R){const o=A.cmp=='rest'&&filt()?{j:job,Y:{...an.D,U:an.D.U.filter(u=>!R.S.U.includes(u))}}:an.other&&A.cmp==an.other.j.id?{j:an.other.j,Y:an.other.D}:null;return o&&{o,...compare(R.S,o.Y)}}
const FT=['money','percent','date','period','time','num','contact','bare'];
const unitAt=n=>an.D.U.find(u=>u.a<=n&&n<u.b);
const said=(a,b)=>an.D.W.slice(a,b+1).map(w=>w.x).join(' ').replace(/[.,;:?!…]+$/,'');
const phr=p=>spots(said(p.at[0].a,p.at[0].b),p.at,[N(p.at.length,'time'),p.who.size>1?T('r_two'):''].filter(Boolean).join(' · '));
const factRow=x=>{const c=change(x);return spots(x.said,x.at.map(f=>({u:f.u,a:f.a,b:f.b})),[x.at.length>1?N(x.at.length,'time'):fmt(x.u.s),x.bound&&T('bd_'+BD[x.bound]),c&&x.type=='percent'?T('f_pp',num(c.abs,2),num(c.rel,1)):c?T('f_rel',num(c.rel,1)):'',x.v==null&&x.type!='contact'?T('f_amb'):''].filter(Boolean).join(' · '))};
const BD={'≤':'le','≥':'ge','>':'gt','<':'lt','≈':'ap','=':'eq'};
// группа похожих фраз: своё название, отделить лишнюю
const gname=g=>{const n=own().gn||{},k=Object.keys(n).find(k=>g.at.some(u=>inU(u,+k)));return k?[k,n[k]]:[g.at[0].g,'']};
const grp=(g,note)=>{const t=gname(g)[1]||g.at[0].text,b=el('button','anc',{type:'button',onclick:()=>openList(t,g.at.map(u=>({u})),g)});b.append(el('span','',{textContent:t}),el('span','note',{textContent:note}));return b};
const tie=(d,k,p)=>{d[k]=[...(d[k]||[]),p]},same2=(a,b)=>([p,q])=>inU(a,p)&&inU(b,q)||inU(a,q)&&inU(b,p);
function unlink(u,l){keepAn(d=>{for(const v of l){d.join=(d.join||[]).filter(x=>!same2(u,v)(x));tie(d,'apart',[u.g,v.g])}})}
function unite(u,v){keepAn(d=>{d.apart=(d.apart||[]).filter(x=>!same2(u,v)(x));tie(d,'join',[u.g,v.g])});A.pick=null;const g=an.R.near.find(g=>g.at.includes(u));g?openList(gname(g)[1]||g.at[0].text,g.at.map(u=>({u})),g):openUnit(u)}
function repeats(R){const items=[...R.ph.filter(p=>p.n>3).map(p=>({p,n:p.at.length})),...R.near.map(g=>({g,n:g.at.length}))].sort((a,b)=>b.n-a.n);
 return block('near',T('b_near'),items,x=>x.p?phr(x.p):grp(x.g,[T('r_near',x.n),...x.g.diff.map(d=>T('df_'+d))].join(' · ')),{n:6,none:'n_near'})}
const args=R=>block('args',T('b_args'),pick_(R,'why','eg','but','sum'),u=>card(u,lead(u.tags.filter(t=>['why','eg','but','sum'].includes(t)).map(kindT).join(', '))));
// полоса времени: темы кнопками, под ними отметки; то же самое есть списками ниже
function line(){const U=an.D.U,w=el('div','tline'),t0=0,len=job.duration||U.at(-1)?.e||1,x=s=>(s-t0)/len*100+'%',a=el('div','tseg'),b=el('div','ttick');
 for(const s of tops()){const y=btn(s.name,()=>{A.tab='topics';anDraw()});y.style.cssText=`left:${x(s.s)};width:calc(${(Math.min(len,U[s.b]?.s??s.e)-s.s)/len*100}% - 2px)`;y.title=fmt(s.s)+' '+s.name;a.append(y)}
 b.setAttribute('aria-hidden','true');for(const u of an.R.S.U){const k=kindOf(u);if(!['agree','promise','task','change','refuse','ask'].includes(k))continue;const i=el('i',k=='ask'?'q':['change','refuse'].includes(k)?'c':'d',{title:fmt(u.s)+' '+kindT(k)+': '+u.text.slice(0,90),onclick:()=>openUnit(u)});i.style.left=x(u.s);b.append(i)}
 const l=el('p','note leg');for(const [c,t] of [['d','lg_d'],['c','lg_c'],['q','lg_q']])l.append(el('i',c),T(t)+'  ');const e=el('div','tends');for(const k of [0,.25,.5,.75,1])e.append(el('span','',{textContent:fmt(len*k)}));w.append(a,b,e,l);return w}
const tagHits=t=>(t.words||'').split(',').map(x=>x.trim()).filter(Boolean);
const marksOf=(R,t)=>(own().marks||[]).filter(m=>m.t==t.id).map(m=>an.D.U.find(u=>u.g<=m.g&&m.g<u.h)).filter(u=>u&&R.S.U.includes(u));
const TF=['name','words','note','yes','no'],hex=c=>/^#[0-9a-f]{6}$/i.test(c)?c:'',tcol=t=>hex(t.color)||col(own().tags.indexOf(t));
const tagIn=(t={})=>[...TF.map(k=>{const i=el('input','',{placeholder:T('g_'+k),maxLength:500,value:t[k]||''});i.setAttribute('aria-label',T('g_'+k));return i}),(()=>{const l=el('label','ck'),i=el('input','',{type:'color',value:hex(t.color)||'#b96042'});i.dataset.set=hex(t.color);i.onchange=()=>i.dataset.set=i.value;l.append(i,T('g_color'));return l})()];
const readTag=f=>{const v=[...f.querySelectorAll('input')];return {...Object.fromEntries(TF.map((k,i)=>[k,v[i].value.trim()])),color:v[5].dataset.set}};
function tagBlock(R){const ts=own().tags||[],ks=[...new Set(R.S.U.map(u=>u.k))].sort((a,b)=>a-b),d=el('details','bulk'),f=el('form','tagf',{onsubmit:e=>{e.preventDefault();const t=readTag(f);if(t.name)addTag(t)}});
 d.append(el('summary','',{textContent:T('g_new')}),f);f.append(...tagIn(),btn(T('g_add'),null,'',{type:'submit'}));
 const x=el('div','');x.append(d);let old=[];try{old=JSON.parse(localStorage.tagset||'[]')}catch{}if(!ts.length&&old.length)x.append(btn(T('g_old',old.length),()=>keepAn(q=>{q.tags=old}),'quiet'));
 const up=el('input','',{type:'file',accept:'.json',hidden:true,onchange:async()=>{try{const l=JSON.parse(await up.files[0].text()).tags.filter(t=>t&&typeof t.name=='string'&&t.name.trim()).slice(0,200);if(!l.length)throw 0;keepAn(q=>{q.tags??=[];l.forEach((t,i)=>{if(!q.tags.some(y=>norm(y.name)==norm(t.name)))q.tags.push({id:Date.now().toString(36)+i,name:t.name.slice(0,500),...Object.fromEntries(TF.slice(1).map(k=>[k,String(t[k]||'').slice(0,500)])),color:hex(t.color)})})})}catch{$('ans').className='err';$('ans').textContent=T('g_bad')}}});x.append(btn(T('g_load'),()=>up.click(),'quiet'),up);
 return block('tags',T('b_tags'),ts,t=>{const m=marksOf(R,t),h=tagHits(t).flatMap(w=>kwic(R.S,w,{forms:true})),w=el('div','top'),r=el('div','row'),b=el('b','',{textContent:t.name});b.style.color=tcol(t);w.append(b);for(const [k,p] of [['note',''],['yes',T('g_fit')+': '],['no',T('g_unfit')+': ']])if(t[k])w.append(el('span','note',{textContent:p+t[k]}));
  r.append(btn(T('g_hand',m.length),()=>openList(t.name,m.map(u=>({u})))));if(t.words)r.append(btn(T('g_dict',h.length),()=>openList(t.name,h)));if(ks.length>1)for(const k of ks){const z=m.filter(u=>u.k==k);if(z.length)r.append(btn(nm(k)+' '+z.length,()=>openList(t.name+' · '+nm(k),z.map(u=>({u}))),'quiet'))}
  const ed=el('details','bulk'),ef=el('form','tagf',{onsubmit:e=>{e.preventDefault();const x=readTag(ef);if(x.name)keepAn(q=>{Object.assign(q.tags.find(y=>y.id==t.id),x);localStorage.tagset=JSON.stringify(q.tags)})}});ef.append(...tagIn(t),btn(T('x_ok'),null,'',{type:'submit'}));ed.append(el('summary','',{textContent:T('edit')}),ef);
  r.append(btn(T('g_del'),()=>keepAn(q=>{q.tags=q.tags.filter(y=>y.id!=t.id);q.marks=(q.marks||[]).filter(y=>y.t!=t.id)}),'quiet'));w.append(r,ed);return w},{n:50,none:'g_none',extra:x})}
function addTag(t,u){keepAn(d=>{const id=Date.now().toString(36);(d.tags??=[]).push({id,...t});if(u)(d.marks??=[]).push({t:id,g:u.g});localStorage.tagset=JSON.stringify(d.tags)});if(u)openUnit(u)}

/* ---------- панель «Основания» ---------- */
let from_=null,by_='';
// каким методом найдено: блок, из которого открыли, и вид самой фразы
function methods(){const k=A.u&&kindOf(A.u),s=document.activeElement?.closest?.('.ab')?.querySelector('.how')?.dataset.h;if(s||$('anp').hidden)by_=s||'';
 const l=[...new Set([by_,k&&(k=='ask'||k=='change'?k:'deals')])].filter(x=>METHOD[x]),d=el('div','how');d.append(...l.map(meth));return d}
function panel(title,...x){const p=$('anp'),m=methods(),h=el('div','row'),c=btn('',closeP,'icon quiet',{title:T('close')});c.append(ic('x'));c.setAttribute('aria-label',T('close'));h.append(el('h3','',{textContent:title}));if(panelBack)h.append(btn(T('back'),()=>{const b=panelBack;panelBack=null;b()},'quiet'));h.append(c);if(p.hidden)from_=document.activeElement?.dataset?.u;p.replaceChildren(h,m,...x);p.hidden=false;document.body.classList.add('withp');p.scrollTop=0;h.firstChild.tabIndex=-1}
function closeP(){$('anp').hidden=true;document.body.classList.remove('withp');const u=A.u?.i??from_;A.u=null;panelBack=null;anMarkOn();document.querySelector(`.anc[data-u="${u}"]`)?.focus()}
const anMarkOn=()=>document.querySelectorAll('.anc[data-u]').forEach(b=>b.classList.toggle('on',+b.dataset.u==A.u?.i));
// все места, где это сказано
function findText(q){anTab('an');Object.assign(A,{tab:'words',q});anDraw();openList('«'+q+'»',kwic(an.R.S,q,{forms:true}))}
function openList(title,at,g){A.u=null;anMarkOn();const l=el('ul','anl kw');for(const {u,a,b} of at.slice(0,500)){const li=el('li',''),x=el('button','anc',{type:'button',onclick:()=>{panelBack=()=>openList(title,at,g);openUnit(u,true)}}),n=el('span','note');
  if(job.speakers>1)n.append(who_(u.k),' · ');n.append(fmt(an.D.W[a??u.a].s));const hit=new Set();if(a!=null)for(let i=a;i<=b;i++)hit.add(i);x.append(n,g?quote(u,null,null,only(an.D,u,an.D,u==at[0].u?at[1].u:at[0].u)):a==null?quote(u):quote(u,Math.max(u.a,a-9),Math.min(u.b-1,b+9),hit));const z=el('span','row');z.append(play(an.D.W[a??u.a].s));if(g)z.append(btn(T('r_split'),()=>{const o=g.at.filter(v=>v!=u);unlink(u,o);const y=an.R.near.find(y=>y.at.includes(o[0]));y?openList(gname(y)[1]||y.at[0].text,y.at.map(u=>({u})),y):closeP()},'quiet'));li.append(x,z);l.append(li)}
 if(g){const [k,v]=gname(g),i=el('input','',{value:v,placeholder:T('r_name'),maxLength:200,onchange:()=>keepAn(d=>{d.gn??={};i.value.trim()?d.gn[k]=i.value.trim():delete d.gn[k]})});i.setAttribute('aria-label',T('r_name'));l.prepend(el('li',''));l.firstChild.append(i)}
 panelBack=null;panel(title+' · '+at.length,at.length?l:el('p','note',{textContent:T('an_none')}))}
function openUnit(u,keep){if(!keep)panelBack=null;if(A.u!=u)A.ctx=2;A.u=u;anMarkOn();const D=an.D,r=rev(u),o=[],cx=el('div','ctx'),pv=el('div','');
 for(const v of D.U.slice(Math.max(0,u.i-A.ctx),u.i+A.ctx+1)){const p=el('p',v==u?'me':'');p.append(el('span','note',{textContent:fmt(v.s)+' '}));if(job.speakers>1)p.append(who_(v.k),': ');p.append(quote(v,null,null,v==u?u.hit:null));cx.append(p)}
 const c=el('div','row');if(job.audio)c.append(btn(T('hear'),()=>seek(Math.max(0,D.W[u.a].s-.2)),'pri',{i:'play'}));c.append(btn(T('e_text'),()=>jump(u),'',{i:'text'}),btn(T('e_prot'),()=>{const t={start:u.s,speaker:u.k,text:u.text};pv.replaceChildren(el('p','note',{textContent:T('e_will')}),el('p','',{textContent:pline(t)}),btn(T('e_put'),e=>{e.target.textContent=mark(t)?T('e_in'):T('e_was');e.target.disabled=true},'pri'))},'',{disabled:$('pt').readOnly,i:'list'}),btn(T('e_copy'),async e=>{const b=e.target;await navigator.clipboard.writeText(`«${u.text}» (${job.speakers>1?nm(u.k)+', ':''}${fmt(u.s)}, ${job.title})`);b.textContent=T('copied')}),btn(T('e_more'),()=>{A.ctx+=4;openUnit(u,true)},'quiet'));
 o.push(cx,c,pv);const why=[u.kind&&T('e_rule',kindT(u.kind),[...u.hit].map(n=>D.W[n].x).join(' ')||'?'),...u.tags.filter(t=>t!=u.kind).map(kindT)].filter(Boolean).join(' · ');if(why)o.push(el('p','note',{textContent:why}));
 // связи - только кандидаты
 const rel=[],add=(t,v,like)=>v&&rel.push([t,v,like]);if(kindOf(u)=='ask')replies(D,u,used().length<2).forEach(v=>add(T('a_next'),v));if(u.tags.includes('change')||u.tags.includes('again'))add(T('c_maybe'),earlier(D,an.L,u));
 for(const v of D.U.slice(u.i+1))if((v.tags.includes('change')||v.tags.includes('refuse'))&&an.L[v.i].some(x=>x[0]==u.i&&x[1]>=.2)&&earlier(D,an.L,v)==u)add(T('c_later'),v);
 for(const [j,s] of an.L[u.i])if(s>=.35&&rel.length<8&&!rel.some(x=>x[1].i==j)){const f=differ(D,u,D.U[j]);add(T('r_like')+(f.length?' ('+f.map(d=>T('df_'+d)).join(', ')+')':''),D.U[j],true)}
 if(rel.length){const l=el('ul','anl kw');for(const [t,v,like] of rel){const li=el('li',''),b=el('button','anc',{type:'button',onclick:()=>{panelBack=()=>openUnit(u);openUnit(v,true)}});b.append(el('span','note',{textContent:t+' · '+(job.speakers>1?nm(v.k)+' · ':'')+fmt(v.s)}),quote(v,null,null,like?only(D,v,D,u):null));const z=el('span','row');z.append(play(v.s));if(like&&!an.R.near.some(g=>g.at.includes(u)&&g.at.includes(v)))z.append(btn(T('r_join'),()=>unite(u,v),'quiet'));z.append(btn(T('r_un'),()=>{unlink(u,[v]);openUnit(u,true)},'quiet'));li.append(b,z);l.append(li)}o.push(el('h4','',{textContent:T('e_rel')}),el('p','note',{textContent:T('e_rel_n')}),l)}
 // проверка человеком
 const g=el('div','row'),st=(s,t,i)=>{const b=btn(t,()=>{review(u,{s:r.s==s?'':s});next_(u,s&&r.s!=s)},'',{i});b.setAttribute('aria-pressed',r.s==s);return b};const sel=el('select','',{onchange:()=>{review(u,{kind:sel.value==(u.kind||'')?'':sel.value||'none'});openUnit(u,true)}});sel.setAttribute('aria-label',T('e_kind'));sel.add(new Option(T('k_none'),''));for(const k of DEALS)sel.add(new Option(kindT(k),k));sel.value=r.kind&&r.kind!='none'?r.kind:r.kind?'':u.kind||'';
 const nt=el('textarea','',{value:r.note||'',rows:2,maxLength:2000,placeholder:T('e_note'),onchange:()=>review(u,{note:nt.value.trim()})});nt.setAttribute('aria-label',T('e_note'));g.append(st('ok',T('e_ok'),'ok'),st('no',T('e_no'),'x'),st('later',T('e_later'),'clock'),sel);
 const tg=el('div','row chipsel');for(const t of own().tags||[]){const on=(own().marks||[]).some(m=>m.t==t.id&&u.g<=m.g&&m.g<u.h),b=btn(t.name,()=>{keepAn(d=>{d.marks=on?d.marks.filter(m=>!(m.t==t.id&&u.g<=m.g&&m.g<u.h)):[...(d.marks||[]),{t:t.id,g:u.g}]});openUnit(u,true)});b.setAttribute('aria-pressed',on);b.style.color=tcol(t);tg.append(b)}
 const nf=el('form','add',{onsubmit:e=>{e.preventDefault();if(ni.value.trim())addTag({name:ni.value.trim()},u)}}),ni=el('input','',{placeholder:T('g_quick'),maxLength:120}),nb=btn('',null,'icon',{type:'submit',title:T('g_add')});ni.setAttribute('aria-label',T('g_quick'));nb.setAttribute('aria-label',T('g_add'));nb.append(ic('plus'));nf.append(ni,nb);
 o.push(el('h4','',{textContent:T('e_check')}),el('p','note',{textContent:T('e_check_n')}),g,nt,el('h4','',{textContent:T('b_tags')}),tg,nf);
 if(u.i&&!tops().some(t=>t.g==u.g))o.push(btn(T('t_split'),()=>{keepAn(d=>{d.cuts=[...tops().slice(1).map(z=>z.g),u.g].sort((a,b)=>a-b)});A.tab='topics';anDraw()},'quiet'));
 const pk=A.pick!=null&&D.U.find(v=>inU(v,A.pick));o.push(pk&&pk!=u?btn(T('r_with',pk.text.slice(0,60)),()=>unite(pk,u)):btn(pk==u?T('r_wait'):T('r_pick'),()=>{A.pick=pk==u?null:u.g;openUnit(u,true)},'quiet'));
 panel(kindOf(u)?kindT(kindOf(u)):T('e_h'),...o)}
// после решения по пункту сразу открываем следующий непроверенный из того же списка
function next_(u,go){if(!go)return openUnit(u,true);const l=[...document.querySelectorAll('#anl .anc[data-u]')].map(b=>an.D.U[+b.dataset.u]),n=l.find(v=>v.i>u.i&&v.kind&&!rev(v).s);A.tab=='deals'&&n?(openUnit(n),document.querySelector(`.anc[data-u="${n.i}"]`)?.scrollIntoView({block:'nearest'})):openUnit(u,true)}
function jump(u){anTab('text');const s=[];for(let n=u.a;n<u.b;n++){spans[n]?.[2].classList.add('hit');s.push(spans[n]?.[2])}hits.push(s);s[0]?.scrollIntoView({block:'center'})}

/* ---------- выгрузка: одна таблица строк, из неё все форматы ---------- */
function rows(R,all,anon,noq){const o=[],alias=k=>anon?T('speaker',k+1):nm(k),put=(sec,item,value='',unit='',u,q)=>o.push({section:sec,item,value,unit,speaker:u?alias(u.k):'',time:u?fmt(u.s):'',quote:noq||!u?'':q??u.text}),on=t=>all||A.tab==t,ph=x=>noq?'':x;
 if(on('over')){put(T('t_over'),T('n_words'),R.mine.words);put(T('t_over'),T('n_rep'),+(R.rep/(R.mine.words||1)*100).toFixed(1),'%');for(const u of R.key.slice(0,all?20:5))put(T('b_key'),'','','',u)}
 if(on('topics')){for(const t of tops())put(T('b_topics'),noq?T('t_n',t.i+1):t.name,t.words,T('n_words'),{k:an.D.U[t.a].k,s:t.s},'');o.filter(x=>x.section==T('b_topics')).forEach(x=>x.speaker='');for(const t of own().tags||[])for(const u of marksOf(R,t))put(T('b_tags'),t.name,'','',u);if(!noq){for(const p of R.ph.filter(p=>p.n>3))put(T('b_near'),said(p.at[0].a,p.at[0].b),p.at.length,'',p.at[0].u);for(const g of R.near)for(const u of g.at)put(T('b_near'),T('r_near',g.at.length),g.at.length,'',u)}}
 if(on('deals'))for(const k of DEALS)for(const u of inKind(R,k).filter(u=>all||!A.todo||todo_(u)))put(T('t_deals'),[kindT(k),...u.tags.filter(t=>['cond','doubt'].includes(t)).map(kindT),state(u),noq?'':rev(u).note].filter(Boolean).join(' · '),'','',u);
 if(on('people'))for(const p of R.P.list)for(const [k,v,un] of [['n_words',p.words,''],['p_share',+p.share.toFixed(1),'%'],['p_time',Math.round(p.sec),T('u_s')],['p_tshare',+p.time.toFixed(1),'%'],['n_rate',p.rate==null?'':Math.round(p.rate),''],['p_turns',p.turns,''],['p_med',p.med,''],['n_ask',p.asks,'']]){put(T('t_people'),T(k),v,un);o.at(-1).speaker=alias(p.k)}
 if(on('words')){if(!noq)for(const w of words(R.S,A).list.slice(0,100))put(T('b_words'),w.word,w.n,'');for(const f of R.facts)if(!(noq&&f.type=='contact'))put(T('t_facts'),T('f_'+f.type)+(ph(f.said)?': '+f.said:''),f.v??'',f.unit||'',f.u)}
 if(on('cmp')){const C=cmpData(R);if(C){const t=T('t_cmp')+(noq||anon?'':': '+(C.o.j==job?T('m_rest'):C.o.j.title));if(!noq)for(const x of C.same)put(t,T('m_same')+(anon?'':': '+fmt(x.b.s)+' «'+x.b.text+'»'),'','',x.a);for(const x of C.added)put(t,T('m_add')+': '+x.said,'','',x.u);for(const x of C.gone)put(t,T('m_gone')+': '+x.said);if(!noq)for(const x of [...C.mine,...C.other])put(t,x.word,T('m_per',num(x.pa,1),num(x.pb,1)))}}
 return o}
function out_(fmt_){const all=$('xa').value=='all',anon=$('xn').checked,noq=$('xq').checked,R=calc(),r=rows(R,all,anon,noq),names_=x=>anon?used().reduce((s,k)=>names[k]?.trim()?s.replaceAll(names[k].trim(),T('speaker',k+1)):s,x):x;for(const x of r)for(const k of ['item','quote'])x[k]=names_(x[k]);
 const head=[names_(job.title),when(job.created)+' · '+fmt(job.duration),T('x_lang',langs(job).map(lname).join(' + ')),T('x_mode'),filt()?T('x_part',(A.k!=null?(anon?T('speaker',A.k+1):nm(A.k))+', ':'')+(A.lang!=null?(A.lang?lname(A.lang):T('x_nol'))+', ':'')+fmt(A.from)+'–'+fmt(Math.min(A.to,job.duration))):T('x_whole'),T('x_meth',[...new Set(Object.values(METHOD).flatMap(m=>m.split(' · ')))].join('; ')),T('x_warn')];
 if(fmt_=='csv')return csv([['section','item','value','unit','speaker','time','quote'],...r.map(x=>Object.values(x))]);
 if(fmt_=='json')return JSON.stringify({schema:1,title:head[0],created:job.created,duration:job.duration,lang:job.lang,models:[],methods:METHOD,filter:{lang:A.lang,speaker:A.k==null?null:A.k+1,from:A.from,to:A.to==Infinity?null:A.to},tags:own().tags||[],rows:r},null,1);
 const md=fmt_=='md',l=[(md?'# ':'')+head[0],'',...head.slice(1).map(x=>md?x+'  ':x)];let s='';const e=x=>md?x.replace(/([\\`*_[\]<>#|])/g,'\\$1'):x;for(const x of r){if(x.section!=s)l.push('',(md?'## ':'')+(s=x.section)+(md?'':':'));l.push('- '+[x.time&&`[${x.time}]`,x.speaker&&e(x.speaker)+':',x.quote&&'«'+e(x.quote)+'»',x.item&&(x.quote?'- ':'')+e(x.item),x.value!==''&&(x.item?'= ':'')+x.value+(x.unit?' '+x.unit:'')].filter(Boolean).join(' '))}return l.join('\n')+'\n'}

/* ---------- сборка страницы ---------- */
function anTab(t){scrolls[at_]=scrollY;at_=t;document.body.dataset.a=t;for(const b of $('rt_').children){b.setAttribute('aria-selected',b.value==t);b.tabIndex=b.value==t?0:-1}shut();if(t=='an'){shown_='';anDraw()}else{closePq();if(job)appear($('out'))}scrollTo(0,scrolls[t]??scrollY)}
const closePq=()=>{$('anp').hidden=true;document.body.classList.remove('withp');A.u=null};
function anReset(){an=null;past=[];Object.assign(A,F0,{tab:'over',cmp:'',pick:null,q:'',only:'',todo:false,more:{},u:null});scrolls={};closePq();anTab('text')}
function anStale(){an=null;if(A.u)closePq();if(at_=='an')anDraw()}
const toSec=s=>{const p=s.trim().split(':').map(Number);return s.trim()&&p.every(x=>x>=0)?p.reduce((a,x)=>a*60+x,0):null};
let shown_='';
function anDraw(){if(!job||at_!='an')return;const y=scrollY,R=(calc(),an.R),f=document.activeElement?.dataset?.u;
 $('axt').value=ttype();$('axk').replaceChildren(new Option(T('x_all'),''),...used().map(k=>new Option(nm(k),k)));$('axk').value=A.k??'';$('axk').parentElement.hidden=used().length<2;{const l=[...new Set(an.D.U.map(u=>u.lang))];$('axl').replaceChildren(new Option(T('x_anyl'),'*'),...l.map(x=>new Option(x?lname(x):T('x_nol'),x)));$('axl').value=A.lang??'*';$('axl').parentElement.hidden=l.length<2}$('axf').value=fmt(A.from);$('axe').value=fmt(Math.min(A.to,job.duration));$('axc').checked=A.todo;$('axcl').textContent=T('d_todo',R.S.U.filter(todo_).length);$('xw').hidden=true;$('axr').hidden=!filt();$('axu').hidden=!past.length;
 for(const b of $('ant').children){b.setAttribute('aria-selected',b.value==A.tab);b.tabIndex=b.value==A.tab?0:-1}
 $('anl').setAttribute('aria-labelledby','ant_'+A.tab);const n=el('p','note',{textContent:an.D.rules?'':T('an_lang')});n.hidden=an.D.rules;
 {const x=R.S.U.length?V[A.tab](R):[el('p','note',{textContent:T('an_empty')})],i=x.findIndex(e=>e.matches('.ab')),card=l=>{const c=el('div','block');c.append(...l);return c};// показатели отдельной карточкой, найденное - следующей
 $('anl').replaceChildren(n,...(i<0?[x]:[x.slice(0,i),x.slice(i)]).filter(l=>l.length).map(card));if(shown_!=A.tab)appear($('anl'));shown_=A.tab}scrollTo(0,y);if(f!=null)document.querySelector(`#anl .anc[data-u="${f}"]`)?.focus({preventScroll:true})}
function anInit(){
 const tabs=(id,all,pre,go)=>{$(id).replaceChildren(...all.map(v=>{const b=btn(T(pre+v),()=>go(v),'',{value:v,id:id+'_'+v});b.setAttribute('role','tab');return b}));
  $(id).onkeydown=e=>{const l=[...$(id).children],i=l.indexOf(document.activeElement),d={ArrowRight:1,ArrowLeft:-1}[e.key];if(d&&i>=0){e.preventDefault();l[(i+d+l.length)%l.length].focus()}}};
 tabs('rt_',['text','an'],'rt_',anTab);tabs('ant',TABS,'t_',v=>{A.tab=v;anDraw();$('anl').scrollIntoView({block:'nearest'})});
 for(const t of ['speech','interview','meeting'])$('axt').add(new Option(T('ty_'+t),t));$('axt').onchange=()=>keepAn(d=>{d.type=$('axt').value});
 $('axk').onchange=()=>{A.k=$('axk').value===''?null:+$('axk').value;anDraw()};
 $('axl').onchange=()=>{A.lang=$('axl').value=='*'?null:$('axl').value;anDraw()};
 const range=()=>{const a=toSec($('axf').value),b=toSec($('axe').value);A.from=a||0;A.to=b==null||b>=Math.floor(job.duration)?Infinity:Math.max(b,A.from+1);anDraw()};$('axf').onchange=$('axe').onchange=range;
 $('axr').onclick=()=>{Object.assign(A,F0);anDraw()};$('axu').onclick=()=>{const p=past.pop();if(p){keepAn(d=>{for(const k in d)delete d[k];Object.assign(d,JSON.parse(p))},true);if(A.u)openUnit(A.u,true)}};
 $('axc').onchange=()=>{A.todo=$('axc').checked;anDraw()};for(const k of ['xa','xn','xq'])$(k).onchange=()=>$('xw').hidden=true;
 // сначала показываем, что уйдёт в файл
 for(const b of $('xb').children)b.onclick=()=>{const x=out_(b.value),r=rows(calc(),$('xa').value=='all',$('xn').checked,$('xq').checked);$('xi').textContent=T('x_info','.'+b.value,[...new Set(r.map(y=>y.speaker).filter(Boolean))].join(', ')||'-',r.filter(y=>y.quote).length);
  $('xp').value=x.length>20000?x.slice(0,20000)+'\n…':x;$('xw').hidden=false;$('xs').onclick=()=>save(x,'.'+b.value,$('xn').checked?T('rt_an'):job.title+' - '+T('rt_an'))};
 $('xc').onclick=async()=>{await navigator.clipboard.writeText(out_('txt'));flash($('xc'),'p_copy')};
 $('ano').addEventListener('keydown',e=>{if(e.key=='Escape'&&!$('anp').hidden)return closeP();if(e.target.matches('input,textarea,select'))return;
  if(A.u&&['1','2','3'].includes(e.key)){e.preventDefault();review(A.u,{s:['ok','no','later'][e.key-1]});return next_(A.u,true)}
  if(e.key=='ArrowDown'||e.key=='ArrowUp'){const l=[...e.target.closest('#anl,#anp')?.querySelectorAll('.anc')||[]],i=l.indexOf(e.target);if(i>=0){e.preventDefault();l[i+(e.key=='ArrowDown'?1:-1)]?.focus()}}})}
