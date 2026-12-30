// Анализ речи без моделей: подсчёты и правила по готовому тексту. Чистые функции, страницу не трогают (её часть в anview.js).
// Проверка: node tools/test_analysis.js. Номера вида CA-005 - строки реестра методик.
// Место в записи - номер слова g от начала записи: слова в архиве не меняются, даже когда реплику разрезают или отдают другому.
const STOP=new Set(flat(`и в во не ни что он на я с со как а то все она так его но да ты к у же вы за бы по только ее мне было вот от меня еще нет о из ему теперь когда даже ну ли если уже или быть был него до вас нибудь опять уж вам ведь там потом себя ничего ей может они тут где есть надо ней для мы тебя их чем была сам чтоб без будто чего раз тоже себе под будет ж тогда кто этот того потому этого какой ним здесь этом один почти мой тем чтобы нее были куда зачем всех можно при об другой хоть после над больше тот через эти нас про них какая много эту моя свою этой перед чуть том такой им более всегда конечно всю между это эта эти этих этим этому такая такие такое также просто сейчас которые который которая которое которых очень вообще значит типа короче давай давайте нам наш наша наши ваш ваша ваши мои твой свои своих своей весь всем всё сюда туда поэтому либо пока буду будем будут были самый самое самые прям прямо блин ага угу окей ладно хорошо сам сама само сами оно лучше больше меньше что-то кто-то как-то где-то какой-то какая-то какие-то получается понимаешь понимаете знаю знаешь знаете говорю говорит сказал скажем нельзя нужно надо тут допустим например скорее просто-напросто вроде именно точно пусть хотя либо вернее собственно буквально соответственно
і й та у в на що як це я з із зі він вона вони ми ви ти не ні але а то так же ж би б до за по від для про при без під над через між чи або якщо коли де там тут ще вже вже є був була було були бути буде будуть будемо мене мені тебе тобі його йому її їй їх їм нас нам вас вам себе собі цей ця ці цього цьому цим цій цю цих той та ті того тому тим тій ту тих який яка яке які якого яких якій мій моя моє мої твій наш наша наше наші ваш ваша ваше ваші свій своя своє свої свою своїх весь вся все всі всіх всім усе усі дуже просто зараз тоді також теж тільки лише навіть можна треба потрібно ну от ось отже хто чого чому щоб після перед давай давайте добре гаразд сам сама само самі воно краще більше менше щось хтось якось десь якийсь якась якісь виходить розумієш розумієте знаю знаєш знаєте кажу каже сказав наприклад скоріше начебто саме точно хоча або власне буквально відповідно
a an the and or but if of to in on at by for with from as is are was were be been being am i you he she it we they me him her us them my your his its our their this that these those there here not no so do does did done have has had will would can could should shall may might must just very really well okay ok yeah yes right like know think mean got get go going gonna let what which who whom whose when where why how then than too also about into out up down over again more most some any all one i'm you're it's we're they're that's there's don't didn't doesn't isn't aren't wasn't can't won't i'll we'll you'll i've we've i'd let's what's he's she's`).split(/\s+/));
const NEG=/^(?:не|ни|нет|ні|нема|немає|not|no|never|without|без|cannot)$|n't$/;
const CY=/(?:иями|ями|ами|иях|ях|ах|іях|иям|ям|ам|іям|ием|ем|ом|ов|ев|ей|ів|їв|ого|его|ому|ему|ыми|ими|ый|ий|ой|ая|яя|ое|ее|ые|ие|ых|их|ую|юю|ию|ью|ия|ья|ии|ії|ія|ію|єю|ою|[аеиоуыэюяьйіїє])$/;
// грубое начало слова вместо словаря форм: годится, чтобы сблизить «расход» и «расходов», но это не точная лемма
function stem0(w){if(w.length<4||/\d/.test(w))return w;
 if(/^[a-z'-]+$/.test(w)){const x=w.replace(/'s?$/,'').replace(/ies$/,'y').replace(/(?:ing|ed|ly|es|(?<!s)s|e)$/,'');return x.length<3?w:x}
 return w.replace(CY,m=>w.length-m.length<3?'':'\0').replace('\0','')||w}
// свои синонимы («расход, затраты; срок, дедлайн») и слова, которые не показывать
// ponytail: только отдельные слова, фразы-синонимы потребуют разбора по предложению
let SYN=new Map(),HIDE=new Set();const stem=w=>{const s=stem0(w);return SYN.get(s)??s};
function setWords(syn,hide){const l=s=>s.split(',').map(x=>stem0(flat(x.trim()))).filter(Boolean);SYN=new Map(syn.split(/[;\n]/).flatMap(g=>{const a=l(g);return a.slice(1).map(x=>[x,a[0]])}));HIDE=new Set(l(hide))}
const core=x=>flat(parts(x)[1]);

/* ---------- разметка текста ---------- */
// view - реплики так, как их видит человек (после автозамены и фильтра), turns - исходные из архива, langs - языки записи
function anDoc(turns,view,langs){const off=[],W=[];let p=0;for(const t of turns){off.push(p);p+=t.words.length}
 for(const t of view)t.words.forEach((x,i)=>W.push({s:x[0],e:x[1],x:x[2],j:x[3],k:t.speaker,t:t.i,g:off[t.i]+x[4],h:off[t.i]+(t.words[i+1]?.[4]??turns[t.i].words.length),c:core(x[2])}));
 const R=langs.map(l=>MIN[l.split('-')[0]]).filter(Boolean);
 const U=sentences(view).map((s,i)=>{const u={i,a:s.a,b:s.b,k:s.speaker,s:s.start,e:s.end,text:s.text,g:W[s.a].g,h:W[s.b-1].h,w:[]};
  for(let n=s.a;n<s.b;n++)if(W[n].c)u.w.push(n);
  u.st=new Set(u.w.map(n=>W[n].c).filter(content).map(stem));tagUnit(u,W,R);u.lang=langOf(u.text,langs);return u}).filter(u=>u.w.length);
 U.forEach((u,i)=>u.i=i);
 const D={W,U,rules:R.length>0,total:p,apart:()=>false};for(const u of U)u.f=facts(D,u);return D}
// язык предложения: по буквам, которых нет в других языках записи; пусто - не определён
function langOf(text,langs){const l=langs.map(x=>x.split('-')[0]);if(l.length<2)return l[0]||'';const cy=(text.match(/[а-яёіїєґ]/gi)||[]).length,la=(text.match(/[a-z]/gi)||[]).length,cyr=l.filter(x=>['ru','uk','be','bg','sr','mk','kk','ky','mn','tg'].includes(x)),lat=l.filter(x=>!cyr.includes(x));
 if(cy&&la&&Math.min(cy,la)>Math.max(cy,la)*.3)return '';const s=la>cy?lat:cyr;if(s.length==1)return s[0];if(s.includes('ru')&&s.includes('uk')){const u=/[іїєґ]/i.test(text),r=/[ыэъё]/i.test(text);if(u!=r)return u?'uk':'ru'}return ''}
const content=c=>c.length>2&&!STOP.has(c)&&!(HIDE.size&&HIDE.has(stem0(c)))&&!/^[\d.,:%-]+$/.test(c);
const isQ=s=>/\?["»”)]*$/.test(s);
const KINDS=['ask','change','refuse','agree','promise','task','propose','need'],EXTRA=['cond','doubt','when','done','said','why','eg','but','sum','again','ban','fore'];
// речевые действия по словарю. Вопрос - только по знаку «?», внутри вопроса договорённостей и обещаний не ищем (PRAG-002, PRAG-005, PRAG-015)
function tagUnit(u,W,R){u.tags=[];u.hit=new Set();u.neg=u.w.some(n=>NEG.test(W[n].c));u.q=isQ(u.text)&&u.w.length>1;
 const x=flat(u.text),pos=[];let p=0;for(let n=u.a;n<u.b;n++){if(n>u.a&&!W[n].j)p++;pos.push([p,p+=W[n].x.length,n])}
 if(u.q)u.tags.push('ask');
 for(const k of [...KINDS.slice(1),...EXTRA]){if(u.q&&!['propose','cond','when'].includes(k))continue;
  for(const r of R){const m=r[k].exec(x);if(!m)continue;if(!u.tags.includes(k))u.tags.push(k);for(const [a,b,n] of pos)if(b>m.index&&a<m.index+m[0].length)u.hit.add(n)}}
 u.kind=KINDS.find(k=>u.tags.includes(k))||null}
// часть записи: один человек и/или отрезок времени. Предложение берём целиком, если оно началось внутри отрезка
const anSub=(D,{k=null,from=0,to=Infinity,lang=null}={})=>({...D,U:D.U.filter(u=>(k==null||u.k==k)&&(lang==null||u.lang==lang)&&u.s>=from&&u.s<to)});

/* ---------- показатели (CA-003, CA-004, CV-002, CV-003, CV-012, CV-013) ---------- */
function merge(a,gap=0){const o=[];for(const [s,e] of [...a].sort((x,y)=>x[0]-y[0])){const l=o.at(-1);l&&s<=l[1]+gap?l[1]=Math.max(l[1],e):o.push([s,e])}return o}
const sumLen=a=>a.reduce((n,[s,e])=>n+e-s,0);
// голоса -> {total: когда говорит хоть кто-то, voices: сумма по людям, over: когда говорят двое и больше}
function talk(by){const all=[...by.values()].flat(),ev=all.flatMap(([s,e])=>[[s,1],[e,-1]]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]);let n=0,at=0,over=0;
 for(const [t,d] of ev){if(n>1)over+=t-at;n+=d;at=t}return {total:sumLen(merge(all)),voices:sumLen(all),over}}
function mattr(cs,win=50){if(cs.length<win)return null;const m=new Map();let sum=0,n=0;
 cs.forEach((c,i)=>{m.set(c,(m.get(c)||0)+1);if(i>=win){const o=cs[i-win],k=m.get(o)-1;k?m.set(o,k):m.delete(o)}if(i>=win-1){sum+=m.size/win;n++}});return sum/n}
const median=a=>{if(!a.length)return 0;const s=[...a].sort((x,y)=>x-y),m=s.length>>1;return s.length%2?s[m]:(s[m-1]+s[m])/2};
const GAP=.5,PAUSE=2; // секунд: короче - слова одной речи; длиннее - пауза
function voicesOf(D){const {W,U}=D,by=new Map(),turns=[];
 for(const u of U){const l=turns.at(-1);if(l&&l.k==u.k)(l.w+=u.w.length,l.e=Math.max(l.e,u.e));else turns.push({k:u.k,s:u.s,e:u.e,w:u.w.length,u});
  const p=by.get(u.k)||by.set(u.k,{k:u.k,words:0,iv:[],cs:[],asks:0,units:0}).get(u.k);p.words+=u.w.length;p.units++;if(u.q)p.asks++;for(const n of u.w){p.iv.push([W[n].s,W[n].e]);p.cs.push(W[n].c)}}
 const iv=new Map([...by].map(([k,p])=>[k,merge(p.iv,GAP)])),t=talk(iv),words=[...by.values()].reduce((n,p)=>n+p.words,0),next=new Map();
 turns.forEach((x,i)=>{const y=turns[i+1];if(y){const id=x.k+'>'+y.k,z=next.get(id)||next.set(id,{a:x.k,b:y.k,n:0,at:[]}).get(id);z.n++;z.at.push(y.u)}});
 const list=[...by.values()].map(p=>{const mine=turns.filter(x=>x.k==p.k),sec=sumLen(iv.get(p.k)),long=mine.reduce((a,x)=>x.w>a.w?x:a);
  return {k:p.k,words:p.words,share:p.words/words*100,sec,time:t.voices?sec/t.voices*100:0,turns:mine.length,med:median(mine.map(x=>x.w)),long,rate:sec>=10?p.words/sec*60:null,mattr:mattr(p.cs),asks:p.asks,forms:new Set(p.cs).size}}).sort((a,b)=>b.words-a.words);
 const all=merge([...iv.values()].flat()),pauses=[];for(let i=1;i<all.length;i++)if(all[i][0]-all[i-1][1]>=PAUSE)pauses.push([all[i-1][1],all[i][0]]);
 return {list,words,talk:t,turns:turns.length,next:[...next.values()].sort((a,b)=>b.n-a.n),pauses}}

/* ---------- слова и контексты (CA-003, CA-005) ---------- */
function words(D,{forms=false,stop=false}={}){const {W,U}=D,m=new Map();let n=0;const t0=U[0]?.s||0,t1=U.at(-1)?.e||1,base=Array(10).fill(0),bin=s=>Math.min(9,Math.max(0,Math.floor((s-t0)/(t1-t0||1)*10)));
 for(const u of U)for(const i of u.w){const c=W[i].c,b=bin(W[i].s);n++;base[b]++;if(!stop&&!content(c))continue;const id=forms?stem(c):c,x=m.get(id)||m.set(id,{id,n:0,at:[],f:new Map(),bin:Array(10).fill(0)}).get(id);
  x.n++;x.at.push(i);x.bin[b]++;x.f.set(c,(x.f.get(c)||0)+1)}
 const list=[...m.values()].map(x=>{const f=[...x.f].sort((a,b)=>b[1]-a[1]);return {...x,word:f[0][0],f:f.map(y=>y[0]),per:x.n/n*1000,rate:x.bin.map((y,b)=>base[b]?y/base[b]*1000:null),spread:x.bin.filter(Boolean).length}}).sort((a,b)=>b.n-a.n||a.at[0]-b.at[0]);
 return {list,total:n}}
// все места, где сказано слово или фраза: [первое слово, последнее]
function kwic(D,q,{forms=false,cs=false,neg=false}={}){const {W,U}=D,raw=q.trim().split(/\s+/).map(x=>parts(x)[1]).filter(Boolean),f=x=>{const y=cs?x:flat(x);return forms?stem(y):y},qs=raw.map(f),out=[];if(!qs.length)return out;
 for(const u of U)for(let i=0;i+qs.length<=u.w.length;i++){if(!qs.every((c,j)=>f(parts(W[u.w[i+j]].x)[1])==c))continue;
  const a=u.w[i],b=u.w[i+qs.length-1];if(neg&&!u.w.slice(Math.max(0,i-3),i+qs.length+2).some(n=>NEG.test(W[n].c)))continue;out.push({a,b,u})}
 return out}

/* ---------- повторы (CA-007 упрощённо, CA-009, SEM-014 только кандидаты) ---------- */
// одинаковые цепочки слов внутри предложений, от длинных к коротким; вложенные в уже найденные отдельно не показываем
function phrases(D,{min=2,max=12}={}){const {W,U}=D,out=[],done=new Map();let live=null;const lens=[];
 const grams=n=>{const m=new Map();for(const u of U)for(let i=0;i+n<=u.w.length;i++){const w=u.w.slice(i,i+n);if(live&&!live.has(u.i*4096+i)&&n>min)continue;const key=w.map(x=>W[x].c).join(' '),o=m.get(key);const x={u,i,n,a:w[0],b:w[n-1]};o?o.push(x):m.set(key,[x])}
  for(const [k,o] of m)if(o.length<2)m.delete(k);live=new Set([...m.values()].flat().map(x=>x.u.i*4096+x.i));return m};
 for(let n=min;n<=max;n++){const m=grams(n);if(!m.size)break;lens.push([n,m])}
 for(const [n,m] of lens.reverse())for(const [text,o] of m){const cs=text.split(' '),edge=c=>content(c)||NEG.test(c)||/\d/.test(c);
  if(!edge(cs[0])||!edge(cs[n-1])||cs.filter(c=>content(c)||/\d/.test(c)).length<2)continue;
  const at=[];for(const x of o)if(!at.length||at.at(-1).b<x.a)at.push(x);if(at.length<2)continue; // наложения «да да да» считаем один раз
  if(!at.some(x=>!(done.get(x.u.i)||[]).some(([a,b])=>a<=x.a&&b>=x.b)))continue;
  for(const x of at)(done.get(x.u.i)||done.set(x.u.i,[]).get(x.u.i)).push([x.a,x.b]);out.push({text,n,at,who:new Set(at.map(x=>x.u.k))})}
 return out.sort((a,b)=>b.at.length*b.n-a.at.length*a.n||a.at[0].a-b.at[0].a)}
// сколько слов сказано повторно: первые вхождения не считаем, пересечения - один раз
function repeated(D,ph){const s=new Set();for(const p of ph)if(p.n>2)for(const x of p.at.slice(1))for(let i=x.a;i<=x.b;i++)if(D.W[i].c)s.add(i);return s.size}
// похожие предложения: косинус по весу слов, слова из множества предложений весят мало
function links(D,pair=()=>true){const {U}=D,post=new Map();U.forEach((u,i)=>{for(const s of u.st)(post.get(s)||post.set(s,[]).get(s)).push(i)});
 const w=s=>Math.log(1+U.length/post.get(s).length),len=U.map(u=>Math.sqrt([...u.st].reduce((n,s)=>n+w(s)**2,0))),lim=Math.max(25,U.length*.08),L=U.map(()=>[]);
 U.forEach((u,i)=>{const m=new Map();for(const s of u.st){const p=post.get(s);if(p.length>lim)continue;for(const j of p)if(j>i&&pair(i,j))m.set(j,(m.get(j)||0)+w(s)**2)}
  for(const [j,x] of m){const sim=x/(len[i]*len[j]);if(sim>=.15&&!D.apart(u,U[j])){L[i].push([j,sim]);L[j].push([i,sim])}}});
 return L.map(a=>a.sort((x,y)=>y[1]-x[1]).slice(0,12))}
const nums=u=>u.f.filter(f=>f.v!=null).map(f=>f.key).sort().join('|');
// чем два предложения отличаются по существу: такие нельзя считать простым повтором
function differ(D,x,y){const d=[];if(x.k!=y.k)d.push('who');if(nums(x)!=nums(y))d.push('num');if(x.neg!=y.neg)d.push('neg');if(x.tags.includes('cond')!=y.tags.includes('cond'))d.push('cond');
 if(x.f.filter(f=>f.type=='date').map(f=>f.key).join()!=y.f.filter(f=>f.type=='date').map(f=>f.key).join())d.push('date');if(x.q!=y.q)d.push('q');return d}
// каждая группа собрана вокруг одного предложения: «А похоже на Б, Б на В» ещё не значит, что А похоже на В
function near(D,L,min=.55){const {U}=D,used=new Set(),out=[];const deg=U.map((u,i)=>u.st.size<3?0:L[i].filter(([j,s])=>s>=min&&U[j].st.size>2).length);
 for(const i of deg.map((d,i)=>i).filter(i=>deg[i]).sort((a,b)=>deg[b]-deg[a]||a-b)){if(used.has(i))continue;const g=L[i].filter(([j,s])=>s>=min&&U[j].st.size>2&&!used.has(j));if(!g.length)continue;
  const all=[i,...g.map(x=>x[0])].sort((a,b)=>a-b);all.forEach(j=>used.add(j));const first=U[all[0]];out.push({at:all.map(j=>U[j]),diff:[...new Set(all.slice(1).flatMap(j=>differ(D,first,U[j])))]})}
 return out.sort((a,b)=>b.at.length-a.at.length||a.at[0].i-b.at[0].i)}

// фразы, которые человек объединил сам: join - пары номеров слов
function regroup(D,G,join){const at=g=>D.U.find(u=>u.g<=g&&g<u.h);for(const [p,q] of join){const a=at(p),b=at(q);if(!a||!b||a==b)continue;const x=G.find(z=>z.at.includes(a)),y=G.find(z=>z.at.includes(b));if(x&&x==y)continue;
  const m=[...new Set([...(x?.at||[a]),...(y?.at||[b])])].sort((c,d)=>c.i-d.i);G=[...G.filter(z=>z!=x&&z!=y),{at:m,diff:[...new Set(m.slice(1).flatMap(u=>differ(D,m[0],u)))]}]}
 return G.sort((a,b)=>b.at.length-a.at.length||a.at[0].i-b.at[0].i)}
// слова первой фразы, которых нет во второй
const only=(D,u,E,v)=>{const s=new Set(v.w.map(n=>E.W[n].c));return new Set(u.w.filter(n=>!s.has(D.W[n].c)))};
// пары слов, которые стоят рядом чаще, чем вышло бы случайно (CA-007): PMI, не дальше win слов, не меньше min раз
function pairs(D,{win=4,min=3}={}){const {W,U}=D,f=new Map(),m=new Map();let N=0;
 for(const u of U){const k=u.w.map(n=>content(W[n].c)?stem(W[n].c):''),seen=new Set();N+=k.length;k.forEach((a,i)=>{if(!a)return;f.set(a,(f.get(a)||0)+1);
  for(let j=i+1;j<=i+win&&j<k.length;j++){const b=k[j];if(!b||b==a)continue;const id=[a,b].sort().join(' ');if(seen.has(id))continue;seen.add(id);(m.get(id)||m.set(id,[]).get(id)).push({u,a:u.w[i],b:u.w[j]})}})}
 return [...m].filter(x=>x[1].length>=min).map(([id,at])=>{const [a,b]=id.split(' ');return {at,word:W[at[0].a].c+' + '+W[at[0].b].c,pmi:Math.log2(at.length*N/(f.get(a)*f.get(b)))}}).filter(x=>x.pmi>1).sort((x,y)=>y.at.length*y.pmi-x.at.length*x.pmi)}

/* ---------- главное и темы (CA-009, CA-010, CA-011) ---------- */
// TextRank: важнее предложения, похожие на многие другие важные. Дубли пропускаем, сначала берём из разных частей разговора
function keyUnits(D,L,max=20){const {U}=D,n=U.length;if(!n)return [];let r=Array(n).fill(1/n);const out=L.map(a=>a.reduce((s,x)=>s+x[1],0));
 for(let k=0;k<25;k++){const x=Array(n).fill(.15/n);L.forEach((a,i)=>{for(const [j,s] of a)x[j]+=.85*r[i]*s/out[i]});r=x}
 const ok=u=>u.w.length>=6&&u.w.length<=55&&!u.q&&u.st.size>=Math.min(5,Math.ceil(u.w.length*.3)+1),ids=U.map((u,i)=>i).filter(i=>ok(U[i])).sort((a,b)=>r[b]-r[a]),pick=[],t0=U[0].s,len=U[n-1].e-t0||1,part=i=>Math.min(4,Math.floor((U[i].s-t0)/len*5));
 const fresh=i=>!L[i].some(([j,s])=>s>.4&&pick.includes(j));const seen=new Set();
 for(const i of ids)if(pick.length<5&&!seen.has(part(i))&&fresh(i)){pick.push(i);seen.add(part(i))}
 for(const i of ids){if(pick.length>=max)break;if(!pick.includes(i)&&fresh(i))pick.push(i)}
 return pick.map(i=>U[i])}
// TextTiling: граница там, где слова до и после неё сильнее всего расходятся. own - границы, поставленные вручную (номера слов)
function topics(D,own){const {W,U}=D;if(!U.length)return [];let cuts=[];const WIN=120,MIN_=Math.max(150,U.reduce((n,u)=>n+u.w.length,0)/15),seq=U.map(u=>[...u.w].map(n=>W[n].c).filter(content).map(stem)),len=U.map(u=>u.w.length);
 if(own)cuts=own.map(g=>U.findIndex(u=>u.g>=g)).filter(i=>i>0);
 else{const side=(i,d)=>{const m=new Map();let n=0;for(let j=i;j>=0&&j<U.length&&n<WIN;j+=d){n+=len[j];for(const s of seq[j])m.set(s,(m.get(s)||0)+1)}return n<WIN*.6?null:m};
  const cos=(a,b)=>{let x=0;for(const [s,n] of a)x+=n*(b.get(s)||0);const q=m=>Math.sqrt([...m.values()].reduce((n,v)=>n+v*v,0));return x/(q(a)*q(b)||1)};
  const sim=U.map((u,i)=>{if(!i)return null;const a=side(i-1,-1),b=side(i,1);return a&&b?cos(a,b):null}),sm=sim.map((x,i)=>x==null?null:[sim[i-1],x,sim[i+1]].filter(v=>v!=null).reduce((a,b,_,z)=>a+b/z.length,0));
  const dep=sm.map((x,i)=>{if(x==null)return 0;let l=x,r=x;for(let j=i-1;sm[j]!=null&&sm[j]>=l;j--)l=sm[j];for(let j=i+1;sm[j]!=null&&sm[j]>=r;j++)r=sm[j];return l-x+r-x}),d=dep.filter(Boolean),avg=d.reduce((a,b)=>a+b,0)/d.length,sd=Math.sqrt(d.reduce((a,b)=>a+(b-avg)**2,0)/d.length);
  const before=[];len.reduce((a,b,i)=>(before[i]=a,a+b),0);const all=before.at(-1)+len.at(-1);
  for(const i of dep.map((x,i)=>i).filter(i=>dep[i]>avg+sd/2).sort((a,b)=>dep[b]-dep[a]))if(cuts.length<14&&before[i]>=MIN_&&all-before[i]>=MIN_&&!cuts.some(c=>Math.abs(before[c]-before[i])<MIN_))cuts.push(i)}
 cuts=[...new Set([0,...cuts])].sort((a,b)=>a-b);const seg=cuts.map((a,n)=>{const b=cuts[n+1]??U.length,tf=new Map(),f=new Map();
  for(let i=a;i<b;i++)for(const x of U[i].w){const c=W[x].c;if(!content(c))continue;const s=stem(c);tf.set(s,(tf.get(s)||0)+1);const y=f.get(s)||f.set(s,new Map()).get(s);y.set(c,(y.get(c)||0)+1)}
  return {a,b,g:U[a].g,s:U[a].s,e:U[b-1].e,words:len.slice(a,b).reduce((x,y)=>x+y,0),tf,f}});
 for(const s of seg)s.top=[...s.tf].filter(x=>x[1]>1||seg.length==1||s.words<200).map(([w,n])=>[w,n*Math.log(1+seg.length/seg.filter(z=>z.tf.has(w)).length)]).sort((a,b)=>b[1]-a[1]).slice(0,5).map(([w])=>[...s.f.get(w)].sort((a,b)=>b[1]-a[1])[0][0]);
 return seg.map(({tf,f,...s})=>s)}

/* ---------- вопросы и изменения (CV-004, CV-007) ---------- */
// что прозвучало сразу после вопроса: до трёх предложений другого человека в пределах минуты. Ответ ли это, решает человек
function replies(D,u,solo){const out=[];for(let i=u.i+1;i<D.U.length&&out.length<3;i++){const v=D.U[i];if(v.s-u.e>60)break;if(D.apart(u,v))continue;if(!solo&&v.k==u.k){if(out.length)break;continue}if(v.q&&!out.length)break;out.push(v)}return out}
// к чему может относиться поправка: самое похожее более раннее предложение; для «то есть» - предыдущее того же человека
function earlier(D,L,u){const b=(L[u.i]||[]).filter(([j,s])=>j<u.i&&s>=.2).map(x=>x[0]);if(b.length)return D.U[b[0]];
 if(u.tags.includes('again')||u.tags.includes('change')){const p=D.U[u.i-1];if(p&&p.k==u.k&&u.s-p.e<15&&!D.apart(p,u))return p}return null}
// похожие предложения, где у той же единицы другое число
function numChanges(D,L){const out=[];for(const u of D.U)for(const [j,s] of L[u.i]){const v=D.U[j];if(j<=u.i||s<.3)continue;
 for(const f of u.f)for(const h of v.f)if(f.v!=null&&h.v!=null&&f.type==h.type&&f.unit==h.unit&&f.key!=h.key&&!u.f.some(z=>z.key==h.key))out.push({from:u,to:v,a:f,b:h})}
 return out.filter((x,i)=>out.findIndex(y=>y.from==x.from&&y.to==x.to)==i)}

/* ---------- сравнение двух записей или частей (CA-008, CA-009) ---------- */
// G2 Даннинга: насколько неслучайна разница частот; 10,83 - порог для p < 0,001
function g2(a,b,n,m){const e=(a+b)/(n+m),t=(x,y)=>x?x*Math.log(x/y):0;return 2*(t(a,n*e)+t(b,m*e))}
function compare(X,Y){const a=words(X,{forms:true}),b=words(Y,{forms:true}),m=new Map(b.list.map(w=>[w.id,w])),all=[...a.list.map(w=>[w,m.get(w.id)]),...b.list.filter(w=>!a.list.some(z=>z.id==w.id)).map(w=>[null,w])];
 const ws=all.map(([p,q])=>({word:(p||q).word,a:p?.n||0,b:q?.n||0,pa:p?.per||0,pb:q?.per||0,g:g2(p?.n||0,q?.n||0,a.total||1,b.total||1)})).filter(w=>w.g>=10.83&&w.a+w.b>2).sort((x,y)=>y.g-x.g);
 const n=X.U.length,U=[...X.U,...Y.U],L=links({U},(i,j)=>i<n&&j>=n),same=[];X.U.forEach((u,i)=>{const z=L[i][0];if(u.st.size>2&&z&&z[1]>=.45&&U[z[0]].st.size>2)same.push({a:u,b:U[z[0]],s:z[1],diff:differ(null,u,U[z[0]]).filter(d=>d!='who')})});
 const f=factList(X).filter(x=>x.type!='contact'&&(x.type!='num'||x.unit)),h=factList(Y).filter(x=>x.type!='contact'&&(x.type!='num'||x.unit)),k=l=>new Set(l.map(x=>x.key)),fk=k(f),hk=k(h);
 return {mine:ws.filter(w=>w.pa>w.pb),other:ws.filter(w=>w.pb>w.pa),same:same.sort((x,y)=>y.s-x.s),added:f.filter(x=>!hk.has(x.key)),gone:h.filter(x=>!fk.has(x.key))}}

/* ---------- числа, суммы, даты, контакты (CA-014) ---------- */
const NW=new Map();for(const [v,s] of Object.entries({0:'ноль|нуль|zero',1:'один|одна|одно|одного|одной|одну|одним|одне|однієї|one',2:'два|две|двух|двум|двумя|дві|двох|двом|two',3:'три|трех|трем|тремя|трьох|трьом|three',4:'четыре|четырех|четырем|чотири|чотирьох|four',5:"пять|пяти|пятью|п'ять|п'яти|five",6:'шесть|шести|шестью|шість|six',7:'семь|семи|сім|seven',8:'восемь|восьми|вісім|eight',9:"девять|девяти|дев'ять|дев'яти|nine",10:'десять|десяти|десятью|ten',11:'одиннадцать|одиннадцати|одинадцять|одинадцяти|eleven',12:'двенадцать|двенадцати|дванадцять|дванадцяти|twelve',13:'тринадцать|тринадцати|тринадцять|тринадцяти|thirteen',14:'четырнадцать|четырнадцати|чотирнадцять|чотирнадцяти|fourteen',15:"пятнадцать|пятнадцати|п'ятнадцять|п'ятнадцяти|fifteen",16:'шестнадцать|шестнадцати|шістнадцять|шістнадцяти|sixteen',17:'семнадцать|семнадцати|сімнадцять|сімнадцяти|seventeen',18:'восемнадцать|восемнадцати|вісімнадцять|вісімнадцяти|eighteen',19:"девятнадцать|девятнадцати|дев'ятнадцять|дев'ятнадцяти|nineteen",20:'двадцать|двадцати|двадцять|twenty',30:'тридцать|тридцати|тридцять|thirty',40:'сорок|сорока|forty',50:"пятьдесят|пятидесяти|п'ятдесят|п'ятдесяти|fifty",60:'шестьдесят|шестидесяти|шістдесят|sixty',70:'семьдесят|семидесяти|сімдесят|seventy',80:'восемьдесят|восьмидесяти|вісімдесят|eighty',90:"девяносто|девяноста|дев'яносто|ninety",100:'сто|ста',200:'двести|двухсот|двісті|двохсот',300:'триста|трехсот|трьохсот',400:'четыреста|четырехсот|чотириста',500:"пятьсот|пятисот|п'ятсот",600:'шестьсот|шестисот|шістсот',700:'семьсот|семисот|сімсот',800:'восемьсот|восьмисот|вісімсот',900:"девятьсот|девятисот|дев'ятсот"}))for(const x of s.split('|'))NW.set(x,+v);
const MULT=[[3,/^(?:тысяч\p{L}*|тыс|тис|тисяч\p{L}*|thousand|k|к)$/u],[6,/^(?:миллион\p{L}*|млн|мільйон\p{L}*|million|mln)$/u],[9,/^(?:миллиард\p{L}*|млрд|мільярд\p{L}*|billion|bn)$/u]];
const UNIT=[['money','EUR',/^(?:евро|євро|euros?|eur|€)$/],['money','USD',/^(?:доллар\p{L}*|долар\p{L}*|dollars?|usd|\$)$/u],['money','UAH',/^(?:гривн\p{L}*|гривен\p{L}*|гривень|грн|uah|hryvnias?|₴)$/u],['money','RUB',/^(?:рубл\p{L}*|руб|rub|₽)$/u],['money','GBP',/^(?:фунт\p{L}*|pounds?|gbp|£)$/u],
 ['percent','%',/^(?:процент\p{L}*|відсот\p{L}*|percent|%)$/u],
 ['period','min',/^(?:минут\p{L}*|мин|хвилин\p{L}*|хв|minutes?|min)$/u],['period','h',/^(?:час|часа|часов|часу|годин\p{L}*|hours?)$/u],['period','day',/^(?:день|дня|дней|дні|днів|days?|сутки|суток)$/],['period','week',/^(?:недел\p{L}*|тижн\p{L}*|тиждень|weeks?)$/u],['period','month',/^(?:месяц\p{L}*|місяц\p{L}*|months?)$/u],['period','year',/^(?:год|года|лет|годам?|рік|роки|років|року|years?)$/],['period','s',/^(?:секунд\p{L}*|seconds?)$/u]];
const MONTH=[/^(?:январ\p{L}*|січ(?:ень|н\p{L}*)|january)$/u,/^(?:феврал\p{L}*|лют(?:ий|ого|ому)|february)$/u,/^(?:март\p{L}?|берез(?:ень|н\p{L}*)|march)$/u,/^(?:апрел\p{L}*|квіт(?:ень|н\p{L}*)|april)$/u,/^(?:ма[йяе]|трав(?:ень|н\p{L}*)|may)$/u,/^(?:июн\p{L}*|черв(?:ень|н\p{L}*)|june)$/u,/^(?:июл\p{L}*|лип(?:ень|н\p{L}*)|july)$/u,/^(?:август\p{L}*|серп(?:ень|н\p{L}*)|august)$/u,/^(?:сентябр\p{L}*|верес(?:ень|н\p{L}*)|september)$/u,/^(?:октябр\p{L}*|жовт(?:ень|н\p{L}*)|october)$/u,/^(?:ноябр\p{L}*|листопад\p{L}*|november)$/u,/^(?:декабр\p{L}*|груд(?:ень|н\p{L}*)|december)$/u];
const DAY=[/^(?:понедельник\p{L}*|понеділ\p{L}*|mondays?)$/u,/^(?:вторник\p{L}*|вівтор\p{L}*|tuesdays?)$/u,/^(?:сред[ауые]|серед[аиіу]|wednesdays?)$/,/^(?:четверг\p{L}*|четвер|четверг?а|thursdays?)$/u,/^(?:пятниц\p{L}*|п'ятниц\p{L}*|fridays?)$/u,/^(?:суббот\p{L}*|субот\p{L}*|saturdays?)$/u,/^(?:воскресень\p{L}*|неділ\p{L}*|sundays?)$/u];
const REL=[['today',/^(?:сегодня|сьогодні|today|tonight)$/],['tomorrow',/^(?:завтра|tomorrow)$/],['after',/^(?:послезавтра|післязавтра)$/],['yesterday',/^(?:вчера|вчора|учора|yesterday)$/]];
const BOUND=[['≤',/^(?:не (?:более|больше|свыше|позднее|позже)|не (?:більше|пізніше)|максимум|up to|at most|no more than|max)$/],['≥',/^(?:не (?:менее|меньше|раньше|ранее)|не (?:менше|раніше)|минимум|мінімум|хотя бы|at least|no less than)$/],['≤',/^(?:до|under|below)$/],['>',/^(?:более|больше|свыше|понад|більше|over|above|more than)$/],['<',/^(?:менее|меньше|менше|less than)$/],['≈',/^(?:около|примерно|приблизительно|почти|приблизно|близько|майже|about|around|roughly|nearly)$/],['=',/^(?:ровно|рівно|exactly)$/]];
// десятичный сдвиг строкой: «1,5 млн» = 1500000 без погрешности
function shift(s,n){let [a,b='']=s.split('.');b=b.padEnd(n,'0');a=(a+b.slice(0,n)).replace(/^0+(?=\d)/,'');b=b.slice(n).replace(/0+$/,'');return b?a+'.'+b:a}
// «1,500»: в английском это тысяча пятьсот, в русском может быть и полтора - тогда значения нет, показываем как сказано
function digits(s,en){if(/^\d+$/.test(s))return s.replace(/^0+(?=\d)/,'');if(/^\d{1,3}(?:,\d{3})+(?:\.\d+)?$/.test(s))return en?s.replace(/,/g,''):null;if(/^\d{1,3}\.\d{3}$/.test(s))return en?s:null;if(/^\d+[.,]\d+$/.test(s))return s.replace(',','.').replace(/\.?0+$/,'');return null}
function number(w,i,en){const x=w[i].raw.replace(/^[^\p{L}\p{N}$€£₴₽]+/u,'').replace(/[^\p{L}\p{N}%$€£₴₽]+$/u,''),stop=/[^\p{L}\p{N}%$€£₴₽'’]$/u.test(w[i].raw);let m;
 if(m=/^([$€£₴₽])?(\d[\d.,]*)(?:[-–—](\d[\d.,]*))?(%|[$€£₴₽]|k|к|млн|тыс)?$/u.exec(x)){let s=m[2],to=m[3],b=i+1,end=stop;
  if(!to&&/^\d{1,3}$/.test(s))while(!end&&w[b]&&/^\d{3}\P{L}*$/u.test(w[b].raw)&&/^\d{3}[^\d%$€]*$/.test(w[b].raw)){s+=w[b].raw.slice(0,3);end=/\D$/.test(w[b].raw);b++}
  let v=digits(s,en),v2=to&&digits(to,en),sign=m[1]||m[4],p=0;if(sign&&/^(?:k|к|тыс)$/.test(sign)){p=3;sign=null}if(sign=='млн'){p=6;sign=null}
  if(!end&&!sign)for(const [n,r] of MULT)if(w[b]&&r.test(w[b].c)){p=n;end=/[,.;:?!]$/.test(w[b].raw);b++;break}
  return {v:v&&shift(v,p),to:v2&&shift(v2,p),b,sign,end,big:p>0,dig:true}}
 if(/^(?:полтор[аы]|півтора|півтори)$/.test(w[i].c)){for(const [n,r] of MULT)if(w[i+1]&&r.test(w[i+1].c))return {v:shift('1.5',n),b:i+2,big:true};return {v:'1.5',b:i+1}}
 let sum=0,cur=0,last=Infinity,b=i,big=false,end=false;
 while(b<w.length&&!end){const c=w[b].c,v=NW.get(c),mu=MULT.find(([,r])=>r.test(c)&&c.length>1);
  if(v!=null&&(b==i||v<last&&(last>=100?v<100:last>=20&&v<10&&v))){cur+=v;last=v}
  else if(c=='hundred'&&cur>0&&cur<10){cur*=100;last=100}
  else if(mu&&(cur||b==i)){sum+=(cur||1)*10**mu[0];cur=0;last=Infinity;big=true;const y=NW.get(w[b+1]?.c);if(y==null){b++;break}}
  else break;
  end=/[,.;:?!]$/.test(w[b].raw);b++}
 return b==i?null:{v:String(sum+cur),b,big,end}}
function facts(D,u){const W=D.W,w=u.w.map(n=>({raw:W[n].x,c:W[n].c,n})),out=[],en=!/[а-яіїєґ]/i.test(u.text),flatten=(a,b)=>w.slice(a,b).map(x=>x.c).join(' ');
 // дефис вместо пробела («10-процентный») и числа внутри слов не разбираем
 const put=(type,unit,v,a,b,x={})=>{const f={type,unit,v,a:w[a].n,b:w[b-1].n,said:w.slice(a,b).map(y=>y.raw).join(' ').replace(/^[^\p{L}\p{N}$€£₴₽]+|[.,;:?!»”")]+$/gu,''),u,...x};f.key=[type,unit||'',f.bound&&f.bound!='='?f.bound:'',v??f.said.toLowerCase(),f.to||''].join(' ').trim();out.push(f)};
 const bound=i=>{for(const n of [3,2,1])if(i>=n)for(const [s,r] of BOUND)if(r.test(flatten(i-n,i)))return s;return ''};
 for(let i=0;i<w.length;){const c=w[i].c,raw=w[i].raw;let m;
  if(/\S+@\S+\.\p{L}{2,}/u.test(raw)){put('contact','',null,i,++i);continue}
  if(/^\W*(?:https?:\/\/|www\.)|\p{L}\.(?:com|ua|ee|org|net|eu|io|info)\b/u.test(raw)){put('contact','',null,i,++i);continue}
  if(m=/(?<!\d)([01]?\d|2[0-3]):([0-5]\d)(?!\d)/.exec(raw)){put('time','',m[1].padStart(2,'0')+':'+m[2],i,++i);continue}
  if(m=/(?<!\d)(\d{1,2})[./](\d{1,2})(?:[./](\d{4}|\d\d))?(?![\d%])/.exec(raw)){const [,a,b,y]=m,ok=+a&&+b&&+a<32&&+b<32&&(+a<13||+b<13);
   if(ok&&(y||raw.includes('/'))){const amb=+a<13&&+b<13&&a!=b&&(en||raw.includes('/')),dd=+b>12?b:a,mm=+b>12?a:b;put('date','',amb||!y?null:`${y.length==2?'20'+y:y}-${mm.padStart(2,'0')}-${dd.padStart(2,'0')}`,i,++i,{amb});continue}}
  const mo=MONTH.findIndex(r=>r.test(c)),prev=i?w[i-1].c:'';
  if(mo>=0&&(!/^(?:may|march)$/.test(c)||/^\P{L}*[A-Z]/u.test(raw)&&i)){let a=i,b=i+1,d='';const p=out.at(-1);
   if(p&&p.type=='num'&&p.b==w[i-1]?.n&&+p.v<32){a=w.findIndex(x=>x.n==p.a);d=p.v;out.pop()}
   else if(/^\d{1,2}(?:st|nd|rd|th)?$/.test(w[b]?.c||'')&&en){d=parseInt(w[b].c)+'';b++}
   let y='';if(/^(?:19|20)\d\d$/.test(w[b]?.c||'')){y=w[b].c;b++;if(/^(?:год\p{L}*|рок\p{L}*)$/u.test(w[b]?.c||''))b++}
   put('date','',y&&d?`${y}-${String(mo+1).padStart(2,'0')}-${d.padStart(2,'0')}`:`${d?d.padStart(2,'0')+'.':''}${String(mo+1).padStart(2,'0')}${y?'.'+y:''}`,a,b);i=b;continue}
  const da=DAY.findIndex(r=>r.test(c));if(da>=0&&(da!=2||!/^сред/.test(c)||/^(?:в|к|до|на|по|со|с|эту)$/.test(prev))&&(da!=6||!/^неділ/.test(c)||/^(?:у|в|до|на|цю)$/.test(prev))){put('date','','day'+(da+1),i,++i);continue}
  const re=REL.find(([,r])=>r.test(c));if(re){put('date','',re[0],i,++i);continue}
  const x=number(w,i,en);if(!x){i++;continue}
  let {b}=x,un=x.sign&&UNIT.find(z=>z[2].test(x.sign));if(!un&&!x.end&&w[b]){un=UNIT.find(z=>z[2].test(w[b].c));if(!un&&/^(?:us|американск\p{L}*|американськ\p{L}*)$/u.test(w[b].c)&&w[b+1]){un=UNIT.find(z=>z[2].test(w[b+1].c));if(un)b++}if(un)b++}
  const bd=bound(i),year=/^(?:19|20)\d\d$/.test(x.v||'')&&un?.[1]=='year';
  if(year)put('date','',x.v,i,b);
  else if(un)put(un[0],un[1],x.v,i,b,{bound:bd,...(x.to?{to:x.to}:{})});
  else if(x.dig||x.big||+x.v>=10||MONTH.some(r=>r.test(w[b]?.c||''))){const nx=!x.end&&w[b]&&content(w[b].c)&&!MONTH.some(r=>r.test(w[b].c))&&!NW.has(w[b].c)?stem(w[b].c):'';put('num',nx,x.v,i,b+(nx?1:0),{bound:bd,...(x.to?{to:x.to}:{})})}
  // «с 10% до 15%» - одно изменение, а не два числа
  const q=out.at(-1),p=out.at(-2);
  if(q&&p&&q.type==p.type&&!q.to&&!p.to&&p.v!=null&&q.v!=null&&['money','percent','num','period'].includes(q.type)&&(q.unit==p.unit||!p.unit||p.type=='num')){const pi=w.findIndex(z=>z.n==p.b),qi=w.findIndex(z=>z.n==q.a),fi=w.findIndex(z=>z.n==p.a);
   if(qi-pi==2&&/^(?:до|to)$/.test(w[pi+1].c)&&/^(?:с|со|от|з|із|від|from)$/.test(w[fi-1]?.c||'')){out.splice(-2);put(q.type,q.unit,p.v,fi,b,{to:q.v,range:true})}}
  else if(q&&p&&p.type=='num'&&!p.unit&&['money','percent','period'].includes(q.type)&&p.v!=null){const pi=w.findIndex(z=>z.n==p.b),qi=w.findIndex(z=>z.n==q.a),fi=w.findIndex(z=>z.n==p.a);
   if(qi-pi==2&&/^(?:до|to)$/.test(w[pi+1].c)&&/^(?:с|со|от|з|із|від|from)$/.test(w[fi-1]?.c||'')){out.splice(-2);put(q.type,q.unit,p.v,fi,b,{to:q.v,range:true})}}
  i=Math.max(b,i+1)}
 return out}
// для процентов: разница в пунктах и относительный рост - разные вещи
const change=f=>f.range&&f.to&&+f.v?{abs:+(f.to-f.v).toFixed(6),rel:+((f.to-f.v)/f.v*100).toFixed(1)}:null;
function factList(D){const m=new Map();for(const u of D.U)for(const f of u.f){const x=m.get(f.key)||m.set(f.key,{...f,at:[]}).get(f.key);x.at.push(f)}return [...m.values()]}
// свои термины из словаря программы (формы сближаем) и слова-паразиты
const countList=(D,list,forms=true)=>list.map(q=>({q,at:kwic(D,q,{forms})})).filter(x=>x.at.length).sort((a,b)=>b.at.length-a.at.length);
const FILL={ru:'ну, как бы, вот, типа, короче, значит, это самое, в общем, так сказать, собственно',uk:'ну, як би, от, типу, коротше, значить, це саме, взагалі, так би мовити, власне',en:'um, uh, you know, i mean, kind of, sort of, basically, actually, like'};
// ячейка таблицы: текст, похожий на формулу, обезвреживаем, настоящие числа не трогаем
const csvCell=x=>{if(typeof x=='number')return String(x);let s=String(x??'');if(/^[=+\-@\t\r]/.test(s))s="'"+s;return /[",;\n\r]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s};
const csv=rows=>rows.map(r=>r.map(csvCell).join(',')).join('\r\n')+'\r\n';
