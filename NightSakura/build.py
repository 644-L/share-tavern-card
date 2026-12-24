"""Python 3.10+。仅使用当前目录的公开源码与图包构建两个独立版本。"""
from pathlib import Path
from hashlib import sha256
from urllib.parse import quote
import sys, re, json, zipfile

base = Path(__file__).resolve().parent
src = base / 'src'
scroll = src / 'scroll'
out = Path(sys.argv[1]) if len(sys.argv)>1 else base/'dist'
out.mkdir(parents=True,exist_ok=True)
card = json.loads((src/'card.json').read_text('utf8'))
d = card['data']
scripts = d['extensions']['regex_scripts']
hud = next(x['replaceString'] for x in scripts if x['scriptName']=='MVU 状态视图')
def read(file):
    return (scroll/file).read_text('utf8')
def js(value):
    return json.dumps(value,ensure_ascii=False,separators=(',',':'))
def artwork():
    files={}
    for part in sorted(src.glob('art-*.zip')):
        with zipfile.ZipFile(part) as pack:
            for item in pack.infolist():
                key=item.filename
                if key in files or not re.fullmatch(r'assets/(?:icon/main\.png|hud-[a-f0-9]{32}\.webp)|atlas\.png',key):
                    raise ValueError(key)
                files[key]=pack.read(item)
    expected={a['uri'].removeprefix('embeded://') for a in d['assets']}
    if set(files)!=expected|{'atlas.png'} or len(expected)!=len(d['assets']):
        raise ValueError('素材清单与源文件不一致')
    refs=set(re.findall(r'embeded://(assets/hud-[a-f0-9]{32}\.webp)',js(card)))
    if refs|{'assets/icon/main.png'}!=expected:
        raise ValueError('正文或面板引用缺失')
    return files

def make_scroll(art):
    # 长卷与状态视图共享构建素材。运行时各自通过宿主允许的资源地址读取。
    def parse(tag):
        return json.JSONDecoder().raw_decode(hud.split('const '+tag,1)[1])[0]
    hd=parse('hd=')
    people=parse('portraitLore = ')['people']
    files={}
    def asset(uri):
        path=uri.removeprefix('embeded://')
        key=path.removeprefix('assets/hud-')
        files['assets/'+key]=art[path]
        return key
    places={k:asset(v) for k,v in hd['places'].items()}
    portraits={k:asset(v) for k,v in hd['portraits'].items()}
    aliases={}
    bio={}
    for k,v in people.items():
        if k not in portraits:continue
        for alias in [v.get('title'),*v.get('aliases',[])]:
            if alias and alias not in portraits:aliases.setdefault(alias,k)
        bio[k]={label:str(val)[:160] for label,val in v.get('facts',{}).items() if label in ['种族','能力','职业','住所']}
    short=hud.split('const portraitAliases = {')[1].split('};')[0]
    aliases.update({a:k for k,a in re.findall(r"(\w+):'([^']+)'",short) if k in portraits})
    aliases['因幡天为']='因幡帝'
    maps=parse('maps=')
    locations=set(places)-{'幻想乡总图'}
    journeys=parse('journeys=')
    groups=parse('sceneGroups=')
    info=parse('sceneInfo=')
    if locations!={k for m in maps if m[1] not in journeys for k in m[4]}|{k for group in groups.values() for k in group} or set(hd['maps'])!={m[1] for m in maps}:
        raise ValueError('旅图分卷或拾景清单与素材不一致')
    sheets=[[title,asset(hd['maps'][key]),{n:[x*100/w,y*100/h] for n,(x,y) in points.items()},journeys.get(key)] for title,key,w,h,points in maps]
    scene_aliases=parse('sharedAliases=')
    if not set(scene_aliases.values())<=locations:
        raise ValueError('地点别名指向未知场景')
    resolver=hud[hud.index('const lookupSceneKey ='):hud.index('const regionalPeople =')]
    data=dict(info=info,groups=groups,places=places,portraits=portraits,aliases=aliases,bio=bio,sheets=sheets,sceneAliases=scene_aliases)
    skin=read('夜樱.css')
    for tag,file in [('BRANCH','樱枝.svg'),('MOON','月下.svg')]:
        skin=skin.replace('/*'+tag+'*/','url("data:image/svg+xml,'+quote(read(file))+'")')
    code=read('client.in')
    for tag,val in [('ART',js(data)),('CSS',js(read('长卷.css'))),('RESOLVE',resolver),('SKIN',js(skin)),('WEATHER',read('weather.js'))]:
        if code.count('/*'+tag+'*/')!=1:raise ValueError(tag)
        code=code.replace('/*'+tag+'*/',val)
    if any(x in code for x in ['submitInput','setInput(','openOverlay','<textarea','base64,']):
        raise ValueError('长卷客户端包含禁止片段')
    files.update({'client.js':code.encode(),'index.mjs':read('index.mjs').encode(),'package.json':read('package.json').encode()})
    return files

def write(z,name,body):
    info=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0))
    info.create_system=0
    z.writestr(info,body,compress_type=zipfile.ZIP_STORED if name.endswith(('.png','.webp')) else zipfile.ZIP_DEFLATED)

def main():
    art=artwork()
    files=make_scroll(art)
    pkg=json.loads(read('package.json'))['name']
    prefix='plugins/'+pkg+'/'
    manifest=dict(format='dshcard',formatVersion=1,card=dict(title=d['name'],version=d['character_version']),
                  plugins=[dict(name=pkg,path=prefix,purpose='夜樱长卷阅读样式。读取当前游戏已结算楼层、天气和人物，手记按需查阅历史正文。可选用内置正文。')])
    sums=[]
    for ext in ['charx','dshcard']:
        path=out/(d['name']+'.'+ext)
        with zipfile.ZipFile(path,'x') as z:
            write(z,'card.json',js(card))
            for key,body in sorted(art.items()):
                if key!='atlas.png':write(z,key,body)
            if ext=='dshcard':
                write(z,'dsh.json',js(manifest))
                for key,body in sorted(files.items()):write(z,prefix+key,body)
        with zipfile.ZipFile(path) as z:
            if z.testzip() or json.loads(z.read('card.json'))!=card:raise ValueError(path)
        digest=sha256()
        with path.open('rb') as stream:
            for buf in iter(lambda:stream.read(1024**2),b''):digest.update(buf)
        print(path.name,round(path.stat().st_size/1024**2,2),'MiB')
        sums.append(digest.hexdigest()+'  '+path.name)
    (out/'SHA256SUMS.txt').write_bytes(('\n'.join(sums)+'\n').encode())
if __name__=='__main__':main()
