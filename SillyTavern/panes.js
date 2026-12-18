// 当前卡的只读侧栏。沿用原来的输入框和浮生录。
export function resolvePlace(names,loc){
 const text=String(loc||'')
 return names.find(k=>text.includes(k))||(text.includes('旧地狱温泉街')?'旧地狱街道':'')
}
export function nightPanes(art,url,changeMode,openBook){
 const names=Object.keys(art.places).sort((a,b)=>b.length-a.length)
 const shell=document.createElement('section')
 shell.id='nightpanes'
 shell.innerHTML=`
 <aside class="nl"><nav><button>此地</button><button>足迹</button></nav><section></section></aside>
 <aside class="nr"><nav><button>人物</button><button>行囊</button><button>手记</button></nav><section></section></aside>`

 const head=document.createElement('header')
 head.id='fs-headbar'
 head.innerHTML=`<button data-go="left">此地</button><strong>✦　幻想乡浮生</strong><small></small>
 <button data-go="music" aria-label="显示或收起音乐播放器" aria-pressed="false">♫</button><button data-go="hud">浮生录</button><button data-go="wide">收起双栏</button>
 <button data-go="full">全屏</button><button data-go="back">返回酒馆</button><button data-go="right">人物</button>`
 const btn=k=>head.querySelector('[data-go="'+k+'"]')
 const compact=matchMedia('(max-width:1080px)')
 let current,chatId,choice=[0,0],who=0,ownsFull=false
 const body=document.body
 function drawer(side=''){
  shell.dataset.side=side
  if(side)btn('music').setAttribute('aria-pressed','false')
  for(const k of ['left','right'])btn(k).setAttribute('aria-expanded',String(k===side))
 }
 function closeDrawer(){drawer()}
 function onResize(){if(!compact.matches)closeDrawer()}
 function fullLabel(){btn('full').textContent=document.fullscreenElement?'退出全屏':'全屏'}
 function escape(e){
  if(e.key==='Escape'&&shell.dataset.side)closeDrawer()
 }
 function outside(e){
  if(shell.dataset.side&&!shell.contains(e.target)&&!head.contains(e.target))closeDrawer()
 }
 function collapse(fold){
  body.classList.toggle('nightfold',fold)
  btn('wide').textContent=fold?'展开双栏':'收起双栏'
 }
 head.onclick=async e=>{
  const go=e.target.closest('button')?.dataset.go
  if(go==='music'){closeDrawer();btn('music').setAttribute('aria-pressed',String(btn('music').getAttribute('aria-pressed')!=='true'))}
  if(go==='back')changeMode('native')
  if(go==='hud'){closeDrawer();openBook()}
  if(go==='wide')collapse(!body.classList.contains('nightfold'))
  if(go==='left'||go==='right')drawer(shell.dataset.side===go?'':go)
  if(go==='full'){
   try{
    if(document.fullscreenElement)await document.exitFullscreen()
    else{await document.documentElement.requestFullscreen();ownsFull=true}
   }catch{btn('full').textContent='请按 F11'}
  }
 }
 const failure=()=>{if(!document.fullscreenElement)ownsFull=false;fullLabel()}
 btn('full').hidden=!document.fullscreenEnabled
 const sides=[...shell.querySelectorAll('aside')]
 const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
 const line=(a,b)=>'<div class="nline"><small>'+esc(a)+'</small><span>'+esc(b)+'</span></div>'
 const title=t=>'<h4>'+esc(t)+'</h4>'
 const act=(label,intent)=>'<button class="nact" data-intent="'+esc(intent)+'">'+esc(label)+'<span>＋</span></button>'
 function draw(){
  const s=current.state, plot=s.剧情,p=s.玩家, notes=s.手记,loc=plot.当前地点
  const key=resolvePlace(names,loc)
  head.querySelector('small').textContent='第 '+plot.当前日期+' 日　·　'+plot.当前时段+'　·　'+loc+'　·　'+plot.天气
  const atHome=s.家宅?.宅名&&loc.includes(s.家宅.宅名)
  const incident=plot.异变&&plot.异变!=='无'
  shell.dataset.scene=atHome?'home':incident?'incident':/神社/.test(loc)?'shrine':/地狱/.test(loc)?'ember':'night'
  const pic=(file,cls)=>file?'<img alt="" class="'+cls+'" src="'+url(file)+'">':''
  const list=(Array.isArray(plot.在场)?plot.在场:[]).map(v=>String(v).split(/[｜|]/))
  who=Math.min(who,Math.max(list.length-1,0))
  const [name,race,identity,doing]=list[who]||[]
  const portrait=Object.hasOwn(art.portraits,name)?art.portraits[name]:art.portraits[art.aliases[name]]
  const group=list.map(([n],i)=>'<button data-who="'+i+'" aria-pressed="'+(who===i)+'">'+esc(n)+'</button>').join('')
  const stock=Object.values(p.物品库存||{}).filter(x=>x?.名称)
  const goods=stock.map(x=>line(x.名称+' × '+x.数量,x.位置)).join('')||p.持有物品?.map(x=>line(x,'随身')).join('')
  const listOf=v=>Array.isArray(v)?v:[]
  const lines=v=>listOf(v).map(x=>x&&typeof x==='object'?Object.values(x).filter(v=>typeof v==='string').join(' · '):String(x)).filter(Boolean)
  const section=(label,items)=>items.length?title(label)+items.slice(-3).map(x=>'<p>'+esc(x)+'</p>').join(''):''
  const aliases=name?[name,...Object.keys(art.aliases).filter(n=>art.aliases[n]===name&&n.length>1)]:[]
  const related=items=>lines(items).filter(x=>aliases.some(n=>x.includes(n)))
  const promises=[...lines(notes.人物约定),...lines(s.活动?.约定)]
  const visits=lines(s.主动介入?.最近联系)
  const relation=['信任','恋爱倾向'].map(kind=>{
   const value=aliases.map(n=>s.人物关系?.[kind]?.[n]).find(v=>Number.isFinite(v))
   return value==null?'':line(kind,value)
  }).join('')
  const pin=Object.keys(art.pins).sort((a,b)=>b.length-a.length).find(k=>loc.includes(k))
  const xy=art.pins[pin]
  const map='<button class="nmini" data-page="1" aria-label="打开完整旅图"><img loading="lazy" alt="" src="'+url('atlas.png')+'">'+(xy?'<i style="left:'+xy[0]+'%;top:'+xy[1]+'%"></i>':'')+'<span>展开旅图　↗</span></button>'
  const nearby=xy?Object.entries(art.pins).filter(([k])=>k!==pin).sort((a,b)=>Math.hypot(a[1][0]-xy[0],(a[1][1]-xy[1])/2)-Math.hypot(b[1][0]-xy[0],(b[1][1]-xy[1])/2)).slice(0,3):[]
  const neighbors=nearby.length?title('图上相邻')+nearby.map(([k])=>act(k,'我想打听一下去'+k+'的路。')).join(''):''
  const sceneNote=atHome?title('归宅')+line('宅名',s.家宅.宅名)+line('状态',s.家宅.状态)+section('同住',lines(s.家宅.同住))+section('留宿',lines(s.家宅.留宿))+'<button class="nact" data-page="7">查看家宅　↗</button>':incident?title('异变线索')+'<p>'+esc(notes.眼下线索||plot.异变)+'</p>':''
  const left=choice[0]?map+neighbors+title('走过的地方')+(notes.去过||[]).map(x=>act(x,'我想再去'+x+'看看。')).join(''):`
    <div class="nview">${pic(art.places[key],'nscene')}<em>第 ${esc(plot.当前日期)} 日</em><h3>${esc(loc)}</h3></div>
    ${line('时辰',plot.当前时段)}${line('天候',plot.天气)}${line('异变',plot.异变)}
    ${sceneNote}${title('此刻所念')}<p>${esc(p.当前目标||'暂无打算')}</p>
    ${title('同在此处')}<div class="nwho">${group||'独自一人'}</div>
    ${title('落笔 · 只填入草稿')}${act('环顾四周','我停下脚步，看看四周。')}${name?act('与'+name+'闲谈','我转向'+name+'，问道：“”'):''}`
  const journal=section('待回应',lines(s.主动介入?.待回应))+section('约定',promises)+section('最近往来',visits)
  const right=choice[1]===2?journal+title('眼下线索')+'<p>'+esc(notes.眼下线索||'暂无新线索')+'</p>'+title('近来记下')+(notes.线索||[]).slice(-6).map(x=>'<p>'+esc(typeof x==='string'?x:JSON.stringify(x))+'</p>').join(''):choice[1]===1?title('我的行囊')+line('日元',p.日元)+(goods||'<p>暂未登记物品</p>')+act('查看行囊','我低头清点随身携带的东西。'):`
   ${name?'<div class="nview nface">'+pic(portrait,'nportrait')+'<em>'+esc(race||'在场')+'</em><h3>'+esc(name)+'</h3></div><p>'+esc(identity)+'</p><p>'+esc(doing)+'</p>':'<p>此刻没有人在身边。</p>'}
   ${relation}${section('彼此约定',related(promises))}${section('近来往来',related(visits))}
   ${title('旅人小记')}${line('身份',p.称号)}${line('身体',p.身体状况)}${line('日元',p.日元)}${line('弹幕等级',p.弹幕等级)}`
  sides.forEach((side,i)=>{
   side.querySelectorAll('nav button').forEach((b,n)=>b.setAttribute('aria-pressed',String(n===choice[i])))
   side.querySelector('section').innerHTML=i?right+'<div class="nlinks"><button data-page="5">日历</button><button data-page="6">势力</button><button data-page="7">家宅</button><button data-page="8">修行</button></div>':left+(choice[0]?'':map)
  })
 }
 sides.forEach((side,i)=>side.querySelectorAll('nav button').forEach((b,n)=>b.onclick=()=>{choice[i]=n;draw()}))
 shell.onclick=e=>{
  const b=e.target.closest('button');if(!b)return
  if(b.dataset.page){closeDrawer();openBook(Number(b.dataset.page));return}
  if(b.dataset.who!==undefined){who=+b.dataset.who;choice[1]=0;draw();if(compact.matches)drawer('right')}
  if(b.dataset.intent){
   closeDrawer();const field=document.querySelector('#send_textarea');if(!field)return
   field.value+=(field.value?'\n':'')+b.dataset.intent
   field.dispatchEvent(new Event('input',{bubbles:true}));field.focus()
   if(field.value.endsWith('”'))field.setSelectionRange(field.value.length-1,field.value.length-1)
  }
 }
 return (row,session)=>{
  if(!row){
   if(!shell.isConnected)return
   closeDrawer();btn('music').setAttribute('aria-pressed','false');head.remove();shell.remove();body.classList.remove('nightspread','nightfold')
   document.removeEventListener('keydown',escape)
   document.removeEventListener('pointerdown',outside)
   document.removeEventListener('fullscreenchange',failure)
   compact.removeEventListener('change',onResize)
   if(ownsFull&&document.fullscreenElement)document.exitFullscreen().catch(()=>{})
   ownsFull=false;chatId=current=null;return
  }
  if(!shell.isConnected){
   body.append(shell,head);body.classList.add('nightspread')
   document.addEventListener('keydown',escape)
   document.addEventListener('pointerdown',outside)
   document.addEventListener('fullscreenchange',failure)
   compact.addEventListener('change',onResize)
   fullLabel()
  }
  if(chatId!==session){chatId=session;who=0;choice=[0,0];current=null;closeDrawer()}
  if(row.token!==current?.token||row.id!==current?.id||row.idx!==current?.idx){
   current=row;draw()
  }
 }
}
