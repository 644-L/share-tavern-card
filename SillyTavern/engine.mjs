import book from './book.mjs'
import { starts,greetings,system } from './starts.mjs'
export function clean(obj){
 if(Array.isArray(obj))return obj.filter(x=>!x?.$arrayMeta).map(clean)
 if(obj && typeof obj==='object')return Object.fromEntries(Object.entries(obj).filter(([k])=>!k.startsWith('$')).map(([k,v])=>[k,clean(v)]))
 return obj
}
const normalize=s=>s.replace(/<!--[^]*?-->|\s/g,'')
export function opening(message,sub=s=>s){
 const text=normalize(message.mes)
 const n=greetings.findIndex(g=>normalize(sub(g))===text || normalize(g)===text)
 if(n>=0)return n
 const i=message.swipe_id??0
 if(!starts[i])throw Error('无法识别开场')
 return i
}
function match(key,text){
 const rx=key.match(/^\/(.+)\/([imsu]*)$/)
 return rx?new RegExp(rx[1],rx[2]).test(text):text.toLowerCase().includes(key.toLowerCase())
}
export function prompt(state,input,history,backend=false,budget=6800){
 const scene=state.剧情
 const here=[scene.当前地点,...scene.在场].join('\n')
 const main=[],optional=[]
 for(const item of book){
  if(!item.enabled||item.backend!==backend)continue
  const scan=[here,input,...history.slice(-item.depth)].join('\n')
  const keys=item.keys // Magic realm pages without keys are only loaded by readPage.
  if(!item.constant && (!keys.some(k=>match(k,scan)) || (item.secondary_keys?.length && !item.secondary_keys.some(k=>match(k,scan)))))continue
  const text=item.render(state,input)
  if(!text)continue
  if(item.constant||backend)main.push(text)
  else optional.push({text,rank:item.insertion_order+Number(keys.some(k=>match(k,input)))*500})
 }
 for(const {text} of optional.sort((a,b)=>b.rank-a.rank)){
  if(text.length<=budget){main.push(text);budget-=text.length}
 }
 if(!backend)main.unshift(system)
 return main.join('\n\n')
}
function check(ok,why){if(!ok)throw Error(why)}
const blocked=k=>!k||k.startsWith('$')||['__proto__','prototype','constructor'].includes(k)
function validate(value,model,old,limits={}){
 if(typeof value==='number'){
  check(Number.isFinite(value)&&value>=(limits.min??-Infinity)&&value<=(limits.max??Infinity)&&Math.abs(value-(old??0))<=(limits.maxStep??Infinity),'数值越界')
 }
 if(limits.values)check(limits.values.includes(value),'枚举值不符')
 if(model===null)check(typeof value==='string','需要文字')
 else if(model!==undefined)check(value!==null&&typeof value===typeof model&&Array.isArray(value)===Array.isArray(model),'值类型错误')
 if(value && typeof value==='object'){
  if(Array.isArray(value)){
   const tpl=model?.find(x=>x?.$arrayMeta)?.$meta?.template
   value.forEach((v,i)=>validate(v,tpl,old?.[i]))
  }else{
   for(const k of Object.keys(value)){
    check(!blocked(k),'禁止写入元数据')
    if(model)check(Object.hasOwn(model,k)||model.$meta?.extensible,'未定义字段 '+k)
    validate(value[k],model?.[k]??model?.$meta?.template,old?.[k],model?.$meta?.limits?.[k]??model?.$meta?.limits?.['*'])
   }
   for(const k of Object.keys(model??{}))if(!k.startsWith('$'))check(Object.hasOwn(value,k),'缺少字段 '+k)
  }
 }
}
export function apply(state,answer,index=0){
 const data=typeof answer==='string'?JSON.parse(answer.trim().replace(/^```(?:json)?\s*|\s*```$/gi,'')):answer
 check(Array.isArray(data?.operations)&&data.operations.length<=150,'结算格式错误')
 const next=structuredClone(state)
 for(const a of data.operations){
  check(typeof a.path==='string'&&a.path.startsWith('/stat_data/'),'路径错误')
  const parts=a.path.slice(11).split('/').map(s=>s.replaceAll('~1','/').replaceAll('~0','~'))
  check(parts.length>1&&!parts.some(blocked)&&!(parts[0]==='活动'&&parts[1]==='历日基准'),'禁止写入该路径')
  const key=parts.pop()
  let obj=next,model=starts[index]
  for(const k of parts){
   check(obj&&typeof obj==='object'&&Object.hasOwn(obj,k),'缺少父级 '+k)
   obj=obj[k]
   model=Array.isArray(model)?model.find(x=>x?.$arrayMeta)?.$meta?.template:model?.[k]??model?.$meta?.template
  }
  check(obj&&typeof obj==='object','父级类型错误')
  const arr=Array.isArray(obj),exists=Object.hasOwn(obj,key)
  if(arr)check((key==='-'&&a.op==='add')||(/^(0|[1-9]\d*)$/.test(key)&&+key<obj.length),'列表越界')
  if(a.op==='remove'){
   check(exists&&(arr||model?.$meta?.extensible&&!Object.hasOwn(model,key)),'禁止删除')
   if(arr)obj.splice(+key,1);else delete obj[key]
   continue
  }
  let v=Object.hasOwn(a,'valueJson')?JSON.parse(a.valueJson):a.value
  check(v!==undefined,'缺少值')
  if(a.op==='delta'){
   check(typeof obj[key]==='number'&&typeof v==='number','增量类型错误')
   v+=obj[key]
  }else if(a.op==='add')check(arr?key==='-':!exists&&model?.$meta?.extensible,'不能新增 '+key)
  else check(a.op==='replace'&&exists,'未知操作或字段 '+key)
  const template=arr?model?.find(x=>x?.$arrayMeta)?.$meta?.template:model&&Object.hasOwn(model,key)?model[key]:model?.$meta?.template
  validate(v,template,obj[key],model?.$meta?.limits?.[key]??model?.$meta?.limits?.['*'])
  if(key==='-'&&arr)obj.push(v);else obj[key]=v
 }
 return next
}
