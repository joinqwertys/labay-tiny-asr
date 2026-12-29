// Обработка готового текста: фильтр мата и автозамена. Слово - [начало, конец, текст, слитно, номер в исходной реплике].
const norm=s=>s.toLowerCase().replace(/ё/g,'е');
const PRE='(?:за|вы|до|у|на|по|подъ?|отъ?|объ|съ|разъ|изъ|въ|долбо|недо|про|пере|при|не)?';
const BAD=[
 /^(?:на|по|о|от|за|ни|до|а|при|вы|рас|не|под)?ху[йеяию]/,
 /п[иі]з[дж]/,
 new RegExp('^'+PRE+'еб(?!ург)(?:[аеиуылнтсо]|$)'),new RegExp('^'+PRE+'(?:йоб|їб)'),
 /^бля(?:$|т|д)/,/^муд(?:ак|ач|ил|озв)/,/^сук(?:а|и|у|е|ой|ам|ами|ах)$|^сукин/,
 /^г[ао]ндон/,/^пид[оа]р/,/^залуп/,/^(?:за|на|по|вз|вы)?дроч(?!ен[аыуе]$)/,/^шлюх/,/^манд[аыуе]$/,
 /^(?:mother)?fuck/,/^(?:bull)?shit/,/^bitch/,/^cunt/,/^asshole/];
const isBad=w=>norm(w).split('-').some(p=>BAD.some(r=>r.test(p)));
const parts=x=>x.match(/^([^\p{L}\p{N}]*)(.*?)([^\p{L}\p{N}]*)$/su).slice(1); // знаки до, слово, знаки после
const mask=x=>{const [a,w,b]=parts(x);return isBad(w)?a+w[0]+'***'+b:x};
// строки «было = стало»; пустое «стало» удаляет слово
function parseRules(s){return s.split('\n').map(l=>{const i=l.indexOf('=');if(i<0)return null;
 const f=l.slice(0,i).trim().split(/\s+/).map(x=>norm(parts(x)[1])).filter(Boolean);return f.length?{f,to:l.slice(i+1).trim()}:null}).filter(Boolean).sort((a,b)=>b.f.length-a.f.length)}
function applyRules(words,rules){const out=[],p=words.map(w=>parts(w[2])),n=p.map(x=>norm(x[1]));
 for(let i=0;i<words.length;){
  const r=rules.find(({f})=>f.every((x,k)=>n[i+k]===x&&(k==f.length-1||!/[.?!…]/.test(p[i+k][2]))));
  if(!r){out.push(words[i++]);continue}
  const j=i+r.f.length-1,end=p[j][2];
  if(r.to){let t=r.to;if(/^\p{Lu}/u.test(p[i][1]))t=t[0].toUpperCase()+t.slice(1);out.push([words[i][0],words[j][1],p[i][0]+t+end,words[i][3],words[i][4]])}
  else if(end&&out.length&&/[\p{L}\p{N}]$/u.test(out.at(-1)[2])){const l=out.pop();out.push([l[0],l[1],l[2]+end,l[3],l[4]])}
  i=j+1}
 return out}
const joinWords=ws=>ws.map((w,i)=>(i&&!w[3]?' ':'')+w[2]).join('');
if(typeof module!='undefined')module.exports={isBad,mask,parseRules,applyRules,joinWords};
