export const name='windfall-night-scroll'
export const inject=['tavern']
export function apply({tavern:t}){
 t.handle(name+'/read',async ({gameId,turn,history})=>{
  if(!gameId || typeof gameId!=='string'||!Number.isSafeInteger(turn)||turn<1)throw Error('无效的轮次')
  const card=await t.getGameCardId({gameId})
  if(!card)throw Error('请打开幻想乡浮生')
  const row=await t.getTurn({gameId,turn})
  if(!row)return null
  const scene=row.variables?.stat_data?.剧情||{}
  return {turn,...(history?{text:row.text}:{}),version:row.textVersion,location:scene.当前地点||'',day:scene.当前日期,period:scene.当前时段,weather:scene.天气,
   present:Array.isArray(scene.在场)?scene.在场.map(x=>String(x).split(/[|｜]/)[0]).slice(0,16):[]}
 })
}
