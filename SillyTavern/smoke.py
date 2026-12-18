"""Isolated local ST integration test. Browser only talks to loopback."""
import json,sys,subprocess,shutil,time,socket
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,tempfile
st=Path(os.environ['ST_ROOT']).resolve(strict=True)
assert (st/'server.js').is_file()
tmp=Path('out').resolve(strict=True)
assert (tmp/'pack/extensions/fusheng-night/manifest.json').is_file()
combo='plugins' in sys.argv
mode='plugins' if combo else 'clean'
base=Path(tempfile.mkdtemp(dir=tmp,prefix=mode+'-'))
u=base/'default-user'
u.mkdir(parents=True,exist_ok=True)
plugins=['TavernHelper','ST-Prompt-Template'] if combo else []
if 'rpg' in sys.argv:plugins.extend(['rpg-companion-sillytavern','Siren-Voice'])
for plugin in plugins:
    shutil.copytree(st/'data/default-user/extensions'/plugin,u/'extensions'/plugin,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.git'))
shutil.copytree(tmp/'pack',u,dirs_exist_ok=True)
cfg=base/'config.yaml'
cfg.write_text((st/'default/config.yaml').read_text('utf8').replace('autoUpdate: true','autoUpdate: false').replace('autoDownload: true','autoDownload: false'),encoding='utf8')
settings=json.loads((st/'default/content/settings.json').read_text('utf8'))
settings.update(firstRun=False,main_api='openai')
settings['oai_settings'].update(openai_max_context=32000,stream_openai=False)
(u/'settings.json').write_text(json.dumps(settings),encoding='utf8')
with socket.socket() as s:
    s.bind(('127.0.0.1',0));port=s.getsockname()[1]
url='http://127.0.0.1:'+str(port)
log=(base/'log.txt').open('w')
proc=subprocess.Popen(['node','server.js','--port',str(port),'--configPath',str(cfg),'--dataRoot',str(base),'--browserLaunchEnabled=false','--listen=false'],cwd=st,stdout=log,stderr=log)
try:
 for _ in range(450):
    if proc.poll()!=None:raise RuntimeError('ST startup failed')
    try:
        with socket.create_connection(('127.0.0.1',port),.3):break
    except OSError:time.sleep(.2)
 with sync_playwright() as pw:
    b=pw.chromium.launch(channel='msedge',headless=True,args=['--disable-background-networking'])
    try:
        page=b.new_page(viewport={'width':1440,'height':940})
        page.set_default_timeout(10000)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)[:135]))
        page.on('console',lambda e: print('console',e.text[:140]) if e.type=='error' else None)
        page.on('response',lambda r:print(r.status,r.url[:125]) if r.status>=400 and 'fusheng' in r.url else None)
        requests=[]
        bad=False
        def route(r):
            if not r.request.url.startswith(url+'/'):
                print('blocked external',r.request.url.split('/')[2][:70] if '://' in r.request.url else 'other')
                return r.abort()
            if r.request.url.endswith('/generate'):
                requests.append(r.request.post_data_json)
                ans=json.dumps({'operations':[{'op':'replace','path':'/stat_data/剧情/当前地点','valueJson':'"博丽神社"'},{'op':'replace','path':'/stat_data/剧情/天气','valueJson':'"小雨"'}]}) if 'operations' in r.request.post_data else '**灵梦**：“来喝茶吧。”'
                if 'operations' in r.request.post_data:
                    ops=json.loads(ans)
                    ops['operations'].append({'op':'add','path':'/stat_data/玩家/物品库存/旧伞','valueJson':json.dumps({'名称':'旧伞','数量':1,'位置':'随身行囊','归属':'自有'})}) if len(requests) in (2,4) else None
                    ans=json.dumps(ops)
                if bad and 'operations' in r.request.post_data:ans='oops'
                if requests[-1].get('stream'):
                    packet=json.dumps({'choices':[{'delta':{'content':ans},'index':0}]})
                    return r.fulfill(body='data: '+packet+'\n\ndata: [DONE]\n\n',content_type='text/event-stream')
                return r.fulfill(json={'choices':[{'message':{'role':'assistant','content':ans},'finish_reason':'stop'}]})
            return r.continue_()
        page.route('**/*',route)
        page.goto(url,wait_until='networkidle',timeout=45000)
        ev=page.evaluate
        ev("window.ctx=()=>SillyTavern.getContext();void 0")
        print('load',ev("()=>[typeof fsNightPrepare,typeof TavernHelper,ctx().characters.map(c=>c.name),document.body.innerText.slice(0,75)]"))
        ev("async()=>{let id=ctx().characters.findIndex(c=>c.data?.extensions?.fs_night);if(id<0)throw Error('card missing');(await import('/scripts/extensions/regex/engine.js')).allowScopedScripts(ctx().characters[id]);await Promise.race([ctx().selectCharacterById(id),new Promise(res=>setTimeout(res,2500))])}")
        print('pop',ev("[...document.querySelectorAll('dialog[open]')].map(x=>x.innerText.slice(0,120))"))
        page.wait_for_selector('#fs-bar')
        ev("async()=>{if(ctx().chat.length>1)await (await import('/script.js')).doNewChat()}")
        page.wait_for_timeout(850)
        ev("async()=>{window.st=await import('/script.js');await st.swipe_right()}")
        page.wait_for_timeout(550)
        if page.locator('#rpg-deprecation-close').is_visible():
            page.click('#rpg-deprecation-close')
        def mode_layout(name):
            page.select_option('#fs-mode',name)
            page.wait_for_timeout(180)
        assert page.locator('#nightpanes .nl').is_visible()
        page.locator('#send_textarea').fill('保留草稿')
        if page.locator('[data-go=full]').is_visible():
            page.click('[data-go=full]')
            page.wait_for_function('!!document.fullscreenElement')
            page.click('[data-go=full]')
            page.wait_for_function('!document.fullscreenElement')
        page.click('#fs-headbar [data-go=back]')
        assert ev("!document.querySelector('#nightpanes,.fs-scroll')&&!document.body.dataset.fsNight")
        assert page.locator('#send_textarea').input_value()=='保留草稿'
        page.locator('#send_textarea').fill('')
        mode_layout('scroll')
        assert page.locator('.fs-scroll').count() and not page.locator('#nightpanes').count()
        mode_layout('spread')
        if page.locator('#siren-music-player').count():
            assert not page.locator('#siren-music-player').is_visible()
            page.click('#fs-headbar [data-go=music]')
            assert page.locator('#siren-music-player').is_visible()
            page.click('#fs-headbar [data-go=music]')
        page.click('#nightpanes .nmini')
        page.frame_locator('#fs-panel iframe').locator('nav [data-act="p1"].on').wait_for()
        page.locator('#fs-panel button').click()
        page.click('[data-go=wide]')
        assert not page.locator('#nightpanes .nl').is_visible()
        page.click('[data-go=wide]')
        page.set_viewport_size({'width':390,'height':844})
        page.wait_for_timeout(200)
        page.click('#fs-headbar [data-go=left]')
        print('drawer',ev("[document.querySelector('#nightpanes').dataset.side,innerWidth,document.querySelector('.nl').getBoundingClientRect().toJSON(),getComputedStyle(document.querySelector('.nl')).visibility, document.elementFromPoint(100,150).tagName]"))
        page.screenshot(path=str(base/'left.png'))
        assert page.locator('#nightpanes .nl').is_visible()
        page.click('#nightpanes .nact >> nth=0')
        assert not page.locator('#nightpanes .nl').is_visible()
        assert '四周' in page.locator('#send_textarea').input_value() and not requests
        page.locator('#send_textarea').fill('')
        page.click('#fs-headbar [data-go=right]')
        page.click('#nightpanes .nr nav button >> nth=1')
        page.screenshot(path=str(base/'phone.png'))
        assert page.locator('#nightpanes .nr').is_visible()
        page.keyboard.press('Escape')
        page.set_viewport_size({'width':1680,'height':960})
        page.click('#nightpanes .nr nav button >> nth=0')
        ev("async()=>{for(let i=0;i<4;i++)await st.swipe_right()}")
        page.wait_for_timeout(720)
        page.screenshot(path=str(base/'spread.png'))
        assert page.locator('#nightpanes .nl h3').inner_text()=='旧地狱温泉街'
        assert ev("document.querySelector('.nscene').naturalWidth>0")
        ev("async()=>{for(let i=0;i<4;i++)await st.swipe_left()}")
        page.wait_for_timeout(600)
        print('swipe start' ,ev("[ctx().chat[0].swipe_id,document.querySelector('#fs-bar').innerText]"))
        assert '博丽神社' in page.locator('#fs-bar').inner_text()
        ev("async()=>{await st.swipe_left()}")
        page.wait_for_timeout(550)
        print('bar',page.locator('#fs-bar').inner_text())
        page.screenshot(path=str(base/'chat.png'))
        page.locator('#fs-bar button').first.click()
        page.wait_for_timeout(900)
        fr=page.frame_locator('#fs-panel iframe')
        fr.get_by_text('总览',exact=True).first.wait_for()
        page.screenshot(path=str(base/'hud.png'))
        tabs=fr.locator('nav button:visible')
        print('tabs',tabs.all_text_contents())
        assert tabs.count()==9
        for tab in tabs.all():tab.click()
        page.locator('#fs-panel button').click()
        print('generation',ev("""async()=>{
          const c=ctx(); (await import('/script.js')).setOnlineStatus('mock');c.chatCompletionSettings.openai_max_context=32000;c.chatCompletionSettings.stream_openai=false
          c.chatCompletionSettings.stream_openai=STREAM
          document.querySelector('#send_textarea').value='去博丽神社找灵梦喝茶';await Promise.race([c.generate('normal'),new Promise(r=>setTimeout(r,12000))])
          const s=c.extensionPrompts['fs-night'].value
          return [s.length,s.includes('<%'),s.includes('灵梦'),s.includes('valueJson')]
        }""".replace('STREAM',json.dumps('stream' in sys.argv))))
        assert bool(requests[0]['stream'])==('stream' in sys.argv)
        print('requests',[(len(str(r)),str(r).count('你负责续写'),str(r).count('valueJson')) for r in requests])
        ev("document.querySelector('#chat').scrollTop=99999")
        page.wait_for_timeout(850)
        print('after',page.locator('#fs-bar').inner_text(),len(requests),ev("()=>[ctx().chat.length,ctx().chat.at(-1).extra.fsNightV1?.state.剧情]"))
        print('portrait',ev("[...document.querySelectorAll('.mes_text img')].map(x=>[x.parentNode.tagName,x.closest('div').className,x.naturalWidth,x.closest('div').outerHTML.slice(0,80)])"))
        page.screenshot(path=str(base/'reply.png'))
        assert len(requests)==2 and str(requests[0]).count('你负责续写')==1 and 'valueJson' not in str(requests[0])
        ev("async()=>{await ctx().saveChat();await ctx().reloadCurrentChat()}")
        page.wait_for_timeout(650)
        assert ev("ctx().chat.at(-1).extra.fsNightV1?.state.剧情.天气")== '小雨'
        print('reload ok')
        page.locator('#fs-bar button').first.click()
        fr.get_by_text('总览',exact=True).first.wait_for()
        frame=next(x for x in page.frames if 'hud.html' in x.url)
        assert frame.evaluate("mutateItemMvu('旧伞','person','灵梦')")
        page.locator('#fs-panel button').click()
        ev("async()=>{await ctx().reloadCurrentChat()}")
        page.wait_for_timeout(600)
        page.click('#nightpanes .nr nav button >> nth=1')
        assert '人物保管：灵梦' in page.locator('#nightpanes .nr').inner_text()
        print('inventory',ev("ctx().chat.at(-1).extra.fsNightV1.state.玩家.物品库存.旧伞"))
        assert ev("ctx().chat.at(-1).extra.fsNightV1.state.玩家.物品库存.旧伞.位置")=='人物保管：灵梦'
        ev("""()=>{ctx().extensionSettings.connectionManager.profiles.push({id:'mock',name:'Mock',api:'openai',model:'fs-test'});localStorage.setItem('fsNight.profile','mock')}""")
        ev("async()=>{await st.swipe_right()}")
        page.wait_for_timeout(1500)
        print('reroll',page.locator('#fs-bar').inner_text(),ev("ctx().chat.at(-1).swipe_id"),[r.get('model') for r in requests])
        assert requests[-1].get('model')=='fs-test' and len(requests)==4
        assert ev("ctx().chat.at(-1).extra.fsNightV1?.swipe")==1
        ev("async()=>{await st.swipe_left()}")
        page.wait_for_timeout(650)
        print('rollback',page.locator('#fs-bar').inner_text())
        assert ev("ctx().chat.at(-1).extra.fsNightV1?.swipe")==0 and len(requests)==4
        assert ev("ctx().chat.at(-1).extra.fsNightV1.state.玩家.物品库存.旧伞.位置")=='人物保管：灵梦'
        bad=True
        ev("""async()=>{document.querySelector('#send_textarea').value='我看看院子';await ctx().generate('normal')}""")
        page.wait_for_timeout(350)
        print('bad reply',page.locator('#fs-bar').inner_text())
        assert page.locator('#fs-bar button').last.is_visible() and len(requests)==6
        assert '小雨' in str(requests[4])
        bad=False
        page.locator('#fs-bar input').check()
        page.locator('#fs-bar button').last.click()
        page.wait_for_timeout(750)
        assert len(requests)==7 and requests[-1]['stream'] and ev("ctx().chat.at(-1).extra.fsNightV1?.state.剧情.天气")=='小雨'
        print('retry ok')
        ev("async()=>{await ctx().selectCharacterById(0)}")
        page.wait_for_timeout(300)
        assert ev("!document.querySelector('#fs-bar,.fs-scroll,#nightpanes,#fs-headbar')&&!document.body.dataset.fsNight&&!ctx().extensionPrompts['fs-night']?.value")
        print('switch ok',errors)
        assert not errors
    finally:b.close()
finally:
 if proc.poll() is None:proc.terminate();proc.wait()
 log.close()
