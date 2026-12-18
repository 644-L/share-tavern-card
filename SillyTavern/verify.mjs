import {strict as assert} from 'node:assert'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
const load=file=>import(pathToFileURL(resolve(process.argv[2],'extensions/fusheng-night',file+'.mjs')))
const {starts,greetings}=await load('starts')
const {default:book}=await load('book')
const {apply,prompt,clean,opening}=await load('engine')
assert.equal(book.length,523)
assert.equal(book.filter(x=>x.enabled).length,511)
assert.equal(book.filter(x=>x.backend).length,9)
assert.equal(starts.length,20)
for(const [idx,raw] of starts.entries()){
 const state=clean(raw)
 assert.equal(opening({mes:greetings[idx]}),idx)
 for(const e of book)assert.equal(typeof e.render(state,'灵梦约我去魔界都市看看提灯'),'string')
 for(const input of ['去博丽神社找灵梦喝茶','看看提灯','我买一碗面，再去家里收拾行囊','参与异变，和魔理沙弹幕对战']){
  const front=prompt(state,input,[])
  assert(!/<%|valueJson|<initvar>/.test(front))
  assert(prompt(state,input,[],true).includes('valueJson'))
 }
}
const s=clean(starts[0])
const move=(op,path,value)=>({op,path:'/stat_data/'+path,valueJson:JSON.stringify(value)})
const run=(...operations)=>apply(s,{operations})
const t=run(move('replace','剧情/当前地点','魔界都市'),move('delta','玩家/日元',500),move('add','剧情/在场/-','爱丽丝'),move('add','玩家/物品库存/提灯',{名称:'提灯',归属:'本人',数量:1,位置:'随身行囊'}))
assert.equal(t.玩家.日元,500)
assert.equal(t.玩家.物品库存.提灯.数量,1)
assert.equal(s.玩家.日元,0)
t.剧情.在场=[]
assert(prompt(t,'看看提灯',[],true).includes('魔界规则'))
assert(prompt(t,'看看提灯',[]).includes('灯辨认街道'))
for(const bad of [move('delta','玩家/日元',-6),move('replace','活动/历日基准/年月日','2000-01-01'),move('remove','玩家/物品库存'),move('add','人物/__proto__',{}),move('add','剧情/在场/100','X'),move('delta','人物/灵梦',20),move('replace','剧情/天气',{}),move('replace','剧情/魔界通行','任意')]){
 assert.throws(()=>run(move('delta','玩家/日元',5),bad),bad.path)
 assert.equal(s.玩家.日元,0)
}
console.log('20 starts × 523 render calls, 80 prompt pairs, scene-only Makai, inventory and 8 rejected transactions passed')
