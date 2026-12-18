"""从 NightSakura 通用源稿生成独立 ST 导入包。"""
from pathlib import Path
import re, json, sys, shutil, base64, runpy
from PIL import Image, PngImagePlugin
from io import BytesIO

here=Path(__file__).resolve().parent
out,preact=map(Path,sys.argv[1:3])
if out.exists() and any(out.iterdir()):
    raise SystemExit('请指定全新的空目录，避免混入旧文件。')
src=here.parent/'NightSakura'
# Only load the public builder's definitions.
env=runpy.run_path(str(src/'build.py'),run_name='fs_st')
d,art,js=env['d'],env['artwork'](),env['js']
ext=out/'extensions/fusheng-night'
ext.mkdir(parents=True,exist_ok=True)
def write(name,value):
    (ext/name).write_text(value,encoding='utf8')
for name,data in art.items():
    if name.startswith('assets/hud'):
        (ext/'assets').mkdir(exist_ok=True)
        (ext/name).write_bytes(data)
(ext/'assets/atlas.png').write_bytes(art['atlas.png'])
for name in ['index.js','engine.mjs','style.css','manifest.json','panes.js']:
    shutil.copyfile(here/name,ext/name)
for name,path in [('preact.js','dist/preact.module.js'),('hooks.js','hooks/dist/hooks.module.js'),('LICENSE.txt','LICENSE')]:
    write(name,(preact/path).read_text('utf8').replace('from"preact"','from"./preact.js"').split('//# sourceMappingURL')[0])
client=env['make_scroll'](art)['client.js'].decode()
client=client.replace('window.__ModuleLoader__.load({','export default ({')
client=client[:client.index('  function attach(')]+"""
  function attach(node,id){
    const change=v=>{if(document.body.dataset.fsNight===id)document.body.dataset.fsWidth=v}
    change(width)
    widthListeners.add(change)
    return ()=>widthListeners.delete(change)
  }
"""+client[client.index('  const own='):]
before="names.find(k=>String(loc||'').includes(k))"
assert before in client
art_data,end=json.JSONDecoder().raw_decode(client.split(' art=',1)[1])
client=client.replace(before,"resolvePlace(names,loc)").replace(' art='+js(art_data)+',',' art=nightArt,',1)
assert ' art=nightArt,' in client
client="import {resolvePlace} from './panes.js'\nexport const nightArt="+js(art_data)+"\n"+client
write('scroll.js',client.replace('.fs-portrait',':is(.fs-portrait,.custom-fs-portrait)'))
def compile_entry(content):
    content=content.replace('async title=>','title=>').replace('await readPage','readPage').replace('await getwi','getwi')
    parts=re.split(r'<%([=-]?)(.*?)%>',content,flags=re.S)
    lines=['(stateData,lastUserMessage)=>{let __text="";const getMessageVar=k=>k==="stat_data"?stateData:lastUserMessage,getLocalVar=getMessageVar;']
    for i in range(0,len(parts),3):
        if parts[i]:lines.append('__text+='+js(parts[i])+';')
        if i+1<len(parts):
            op,body=parts[i+1:i+3]
            lines.append('__text+=(('+body+')??"");' if op else body)
    return '\n'.join(lines+['return __text.trim()}'])
book=d.pop('character_book')['entries']
entries=[]
for i in book:
    obj={k:i.get(k) for k in ['id','comment','constant','enabled','keys','secondary_keys','insertion_order']}
    obj['depth']=i['extensions'].get('scan_depth',2)
    obj['backend']=i['comment'].startswith('[mvu_update]')
    entries.append(js(obj)[:-1]+',"render":'+compile_entry(i['content'])+'}')
write('book.mjs','const getwi=rx=>entries.find(x=>x.enabled&&rx.test(x.comment))?.render()||""; const entries= [\n'+',\n'.join(entries)+'\n]; export default entries')
greetings=[];states=[]
for g in [d['first_mes'],*d['alternate_greetings']]:
    states.append(json.loads(g.split('<initvar>')[1].split('</initvar>')[0]))
    greetings.append(g.split('<initvar>')[0].strip())
assert len(states)==20 and len(set(greetings))==20 and len(entries)==523
d['first_mes'],d['alternate_greetings']=greetings[0],greetings[1:]
write('starts.mjs','export const starts='+js(states)+', greetings='+js(greetings)+', system='+js(d['system_prompt']))
hud=env['hud'].split('\n',1)[1].rsplit('\n',1)[0].replace('embeded://','./')
bridge="""<script>
const ctl=parent.__fsNightBridge(window);
window.Mvu=ctl.mvu; window.getCurrentMessageId=()=>ctl.id; window.getLastMessageId=ctl.last;
</script>"""
write('hud.html',hud.replace('<script>',bridge+'<script>',1))
path='/scripts/extensions/third-party/fusheng-night/'
d.pop('assets')
d['name']='幻想乡浮生·夜樱长卷 ST'
d['creator_notes']='SillyTavern 适配试作。需安装 fusheng-night 扩展，允许角色正则用于插图与对白。以下为原作说明。\n'+d['creator_notes']
d['extensions'].pop('dsh_tavern')
d['extensions']['fs_night']='st-1'
scripts=d['extensions']['regex_scripts']=d['extensions']['regex_scripts'][2:]
for i in scripts:i['replaceString']=i['replaceString'].replace('embeded://',path)
# The extension supplies these once, regardless of the user's Prefer Character Prompt settings.
d['system_prompt']=''
meta=PngImagePlugin.PngInfo()
meta.add_text('chara',base64.b64encode(js(dict(spec='chara_card_v2',spec_version='2.0',data=d)).encode()).decode())
icon=Image.open(BytesIO(art['assets/icon/main.png']))
icon.thumbnail((900,1350))
(out/'characters').mkdir(exist_ok=True)
icon.save(out/'characters'/(d['name']+'.png'),pnginfo=meta)
print(len(book),len(scripts),len(states),len(art))
