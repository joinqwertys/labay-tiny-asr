// Короткая проверка «Анализа речи»: node tools/test_analysis.js
const vm = require('vm'), fs = require('fs'), path = require('path'), { deepStrictEqual: eq } = require('assert');
for (const f of ['text', 'minutes', 'analysis']) vm.runInThisContext(fs.readFileSync(path.join(__dirname, '..', 'app', f + '.js'), 'utf8').replace(/^if\(typeof module.*/m, ''), f);
const { anDoc, phrases, repeated, links, earlier, talk, change, near, regroup, setWords, kwic } = vm.runInThisContext('({anDoc,phrases,repeated,links,earlier,talk,change,near,regroup,setWords,kwic})');
// [секунда, говорящий, текст] -> разобранная запись
const doc = rows => { const t = rows.map(([at, speaker, text]) => ({ speaker, words: text.split(' ').map((x, i) => [at + i * .4, at + i * .4 + .3, x, false]) })); return anDoc(t, t.map((x, i) => ({ ...x, i, words: x.words.map((w, n) => [...w, n]) })), ['ru']); };

// 1. доли речи: А 0-10 с, Б 8-14 с
eq(talk(new Map([[0, [[0, 10]]], [1, [[8, 14]]]])), { total: 14, voices: 16, over: 2 });
// 2. повторы: три одинаковые фразы - одна группа и два повтора
let D = doc([[0, 0, 'Подпишем новый договор.'], [5, 1, 'Подпишем новый договор.'], [9, 0, 'Подпишем новый договор.']]), p = phrases(D);
eq([p.length, p[0].at.length, repeated(D, p)], [1, 3, 6]);
// отвязанная фраза уходит из группы, объединённая вручную возвращается; синоним находится
D.apart = (u, v) => u.i == 2 || v.i == 2;
let G = near(D, links(D)); eq(G.map(g => g.at.length), [2]); eq(regroup(D, G, [[0, 6]]).map(g => g.at.length), [3]);
setWords('договор, контракт', ''); eq(kwic(D, 'контракты', { forms: true }).length, 3); setWords('', '');
// 3. числа: 1,5 млн, числа словами, «с 10 до 15%» - 5 пунктов и 50%
const f = s => doc([[0, 0, s]]).U[0].f[0];
eq([f('Нужно 1,5 млн евро.').v, f('Сто двадцать тысяч долларов.').v, change(f('Подняли с десяти до пятнадцати процентов.'))], ['1500000', '120000', { abs: 5, rel: 50 }]);
// 4. предложение, просьба и вопрос - ещё не договорённость и не обещание
for (const s of ['Предлагаю подписать договор.', 'Иван, подготовь договор.', 'Утвердили договор?', 'Пока не утвердили.', 'Я не обещал прислать отчёт.'])
  eq(doc([[0, 0, s]]).U[0].tags.filter(t => t == 'agree' || t == 'promise'), [], s);
// 5. контрольный пример из задания: поправка связана с первым сроком
D = doc([[4, 0, 'Предлагаю сократить расходы на десять процентов.'], [11, 0, 'То есть урезать затраты на 10%.'], [18, 1, 'Только если банк продлит кредит.'], [25, 0, 'Хорошо, но сокращение пока не утверждаем.'], [32, 1, 'Я пришлю расчёт в пятницу.'], [42, 1, 'Поправка, расчёт пришлю в понедельник, не в пятницу.']]);
eq(D.U.map(u => u.kind), ['propose', null, null, 'refuse', 'promise', 'change']);
eq(earlier(D, links(D), D.U[5]).i, 4);
console.log('5 проверок прошли');
